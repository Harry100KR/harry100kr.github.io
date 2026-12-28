# Refused connections in Java's HttpClient

The program behind the post "Java's HttpClient can hide “Connection refused” behind
ClosedChannelException". It makes five requests that fail and prints every exception in the
chain.

```bash
java Refused.java
java -Djdk.httpclient.disableRetryConnect Refused.java   # without the second attempt
```

`output/` holds the output of nine Java versions, plus Java 21 with that property. All runs
used conda-forge builds of OpenJDK on Linux, on December 28, 2026. The last request fills
the waiting line of a local port and relies on Linux leaving further connections unanswered.

This folder is not tested in CI, because a JDK update may change the output at any time.
