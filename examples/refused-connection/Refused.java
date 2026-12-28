import java.io.IOException;
import java.net.ConnectException;
import java.net.HttpURLConnection;
import java.net.InetAddress;
import java.net.ServerSocket;
import java.net.Socket;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpConnectTimeoutException;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.nio.channels.UnresolvedAddressException;
import java.time.Duration;
import java.util.ArrayList;
import java.util.List;

/** Prints the chain of causes for failed connections. Run it with: java Refused.java */
public class Refused {
    interface Call {
        void run() throws Exception;
    }

    public static void main(String[] args) throws Exception {
        System.out.println("java " + Runtime.version().feature());
        int closed = closedPort();
        show("HttpClient.send, port closed", () -> send("127.0.0.1", closed));
        show("HttpClient.sendAsync, port closed", () -> client().sendAsync(
                request("127.0.0.1", closed), HttpResponse.BodyHandlers.discarding()).get());
        show("HttpURLConnection, port closed", () -> ((HttpURLConnection)
                URI.create("http://127.0.0.1:" + closed).toURL().openConnection()).getResponseCode());
        show("HttpClient.send, unknown host", () -> send("no-such-host.invalid", 80));
        full(port -> show("HttpClient.send, no answer", () -> send("127.0.0.1", port)));
    }

    static HttpClient client() {
        return HttpClient.newBuilder().connectTimeout(Duration.ofMillis(500))
                .proxy(HttpClient.Builder.NO_PROXY).build();
    }

    static HttpRequest request(String host, int port) {
        return HttpRequest.newBuilder(URI.create("http://" + host + ":" + port)).build();
    }

    static void send(String host, int port) throws Exception {
        client().send(request(host, port), HttpResponse.BodyHandlers.discarding());
    }

    /** A port that was free a moment ago, so nothing listens on it. */
    static int closedPort() throws IOException {
        try (ServerSocket socket = new ServerSocket(0)) {
            return socket.getLocalPort();
        }
    }

    interface WithPort {
        void accept(int port);
    }

    /** A port whose waiting line is full, so Linux leaves new connections without an answer. */
    static void full(WithPort action) throws Exception {
        List<Socket> waiting = new ArrayList<>();
        try (ServerSocket server = new ServerSocket(0, 1, InetAddress.getByName("127.0.0.1"))) {
            try {
                for (int i = 0; i < 5; i++) {
                    Socket socket = new Socket();
                    waiting.add(socket);
                    socket.connect(server.getLocalSocketAddress(), 200);
                }
            } catch (IOException full) {
                // The line is full now.
            }
            action.accept(server.getLocalPort());
        } finally {
            for (Socket socket : waiting) {
                socket.close();
            }
        }
    }

    static void show(String title, Call call) {
        System.out.println("\n" + title);
        try {
            call.run();
            System.out.println("  no exception");
        } catch (Exception e) {
            for (Throwable t = e; t != null; t = t.getCause()) {
                System.out.println("  " + t.getClass().getName() + ": " + t.getMessage());
            }
            System.out.println("  root cause is ConnectException: " + (root(e) instanceof ConnectException));
            System.out.println("  chain has a ConnectException: " + has(e, ConnectException.class));
            System.out.println("  reason: " + reason(e));
        }
    }

    /** The order matters: all three cases can have a ConnectException in the chain. */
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

    static Throwable root(Throwable t) {
        return t.getCause() == null ? t : root(t.getCause());
    }

    static boolean has(Throwable t, Class<? extends Throwable> type) {
        return t != null && (type.isInstance(t) || has(t.getCause(), type));
    }
}
