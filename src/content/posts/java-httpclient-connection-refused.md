---
title: "Java's HttpClient can hide “Connection refused” behind ClosedChannelException"
description: "From Java 17 to 25, a check on the root cause misses a refused connection and mistakes a timeout for one. The cause is a second connection attempt on a closed channel."
pubDatetime: 2026-12-28T06:30:00Z
featured: false
draft: true
tags:
  - java
  - test-automation
  - root-cause-analysis
summary:
  - "When nothing listens on the port, HttpClient in Java 17, 21 and 25 throws a ConnectException whose root cause is ClosedChannelException and whose message is null. Java 11, 26 and 27 say “Connection refused”."
  - "A check that looks only at the root cause gets it backwards on those versions. It misses the refused connection and matches a timeout."
  - "Search the whole chain, and test for a timeout and an unknown host first."
evidence:
  - title: "The program and its output on nine Java versions"
    url: "https://github.com/Harry100KR/harry100kr.github.io/tree/main/examples/refused-connection"
    shows: "Five failed connections, with the full chain of causes for each version."
  - title: "JDK-8361249"
    url: "https://bugs.openjdk.org/browse/JDK-8361249"
    shows: "The proposal to remove the second attempt, because the channel is already closed."
  - title: "The review on the net-dev list"
    url: "https://www.mail-archive.com/net-dev@openjdk.org/msg09108.html"
    shows: "A JDK developer explains why the second attempt can only end in ClosedChannelException."
---

A test runner often has to know why a connection failed. If the server isn't up yet, it can wait and try again. If the host name is wrong, waiting won't help. With `java.net.http.HttpClient`, one common way to tell these apart fails on Java 17 to 25.

This is what a request to a closed port throws on Java 21, from the outside in:

```text
java.net.ConnectException: null
java.net.ConnectException: null
java.nio.channels.ClosedChannelException: null
```

The words “Connection refused” are gone. The innermost exception, which is where many of us look first, says that a channel was closed.

## The check that gets it backwards

This helper looks reasonable. It walks to the end of the chain and tests what it finds:

```java file="examples/refused-connection/Refused.java"
static Throwable root(Throwable t) {
    return t.getCause() == null ? t : root(t.getCause());
}
```

I ran five failing requests on nine Java versions: 11, 17 and 21 to 27. This table shows whether `root(e) instanceof ConnectException` is true for requests sent with `HttpClient.send`:

| What went wrong     | Java 11 | Java 17 to 25 | Java 26 and 27 |
| ------------------- | ------- | ------------- | -------------- |
| Nothing on the port | true    | false         | true           |
| Unknown host        | false   | false         | false          |
| No answer in time   | true    | true          | true           |

On Java 17 to 25, the only case it matches is the timeout. A retry that depends on this check gives up at once when the server is still starting.

`sendAsync` ends in the same root cause. The older `HttpURLConnection` reports “Connection refused” on every version I ran.

## A second attempt on a closed channel

The JDK source shows where the message goes. When a connection attempt fails with a `ConnectException`, `PlainHttpConnection` in Java 21 tries once more on the same channel:

1. The first attempt is refused. The channel closes itself and throws “Connection refused”.
2. The client sees a `ConnectException`, drops it and calls `connect` again.
3. The channel is already closed, so this call throws `ClosedChannelException`.
4. The client wraps that in a new `ConnectException`. The new one has no message, because the inner one had none.

To check this reading, I switched the second attempt off with the system property `jdk.httpclient.disableRetryConnect`. On Java 17, 21 and 25 the message came back and the `ClosedChannelException` was gone. I used the property only to confirm the cause. It is an internal setting, so I wouldn't ship it as the fix.

The JDK developers found the same thing. [JDK-8361249](https://bugs.openjdk.org/browse/JDK-8361249) proposes to remove this second attempt because it can't work on a closed channel. In the Java 26 source I ran, it is gone.

## Search the chain, and mind the order

A `ConnectException` somewhere in the chain is the reliable sign, but all three failures have one. So the more specific cases go first:

```java file="examples/refused-connection/Refused.java"
static String reason(Throwable e) {
    if (has(e, HttpConnectTimeoutException.class)) {
        return "no answer in time";
    }
    if (has(e, UnresolvedAddressException.class)) {
        return "unknown host";
    }
    if (has(e, ConnectException.class)) {
        return "could not connect";
    }
    return "something else";
}

static boolean has(Throwable t, Class<? extends Throwable> type) {
    return t != null && (type.isInstance(t) || has(t.getCause(), type));
}
```

This gave the right answer for all five requests on all nine versions.

The third answer is less exact than I would like. On Java 17 to 25 nothing in the exception says “refused”, so other failed connections, such as a missing route, may end up there too. For a retry while a server starts, that is good enough. In a failure report, I would write “could not connect” and leave out “refused”.

## Test it with a real closed port

A unit test with a hand-made `new ConnectException("Connection refused")` passes with the wrong helper. That exception has the shape the author expected. The JDK throws a different one.

A real refused connection takes a few lines and no network. Open a `ServerSocket` on port 0, note the port, close the socket, and send a request there.

## Run it yourself

The program is one file without dependencies:

```bash
git clone https://github.com/Harry100KR/harry100kr.github.io.git
cd harry100kr.github.io/examples/refused-connection
java Refused.java
```

I ran it on Linux on December 28, 2026, with conda-forge builds of OpenJDK 11.0.33, 17.0.21, 21.0.13, 22.0.1, 23.0.2, 24.0.2, 25.0.5, 26.0.2 and 27.0.1. I did not test 18 to 20. The no-answer case fills a local queue and depends on Linux. The exact messages can differ between systems.

Claude wrote the program, ran it and drafted this post.

What I haven't checked is how other HTTP clients report the same five failures.
