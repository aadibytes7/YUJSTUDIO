import 'http_client_io.dart'
    if (dart.library.js_interop) 'http_client_web.dart' as impl;
import 'package:http/http.dart' as http;

/// Returns a [BrowserClient] with `withCredentials = true` on Web so FastAPI
/// HttpOnly session cookies are forwarded, and a standard [http.Client] elsewhere.
http.Client createDefaultHttpClient() => impl.createPlatformHttpClient();
