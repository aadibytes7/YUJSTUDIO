import 'dart:convert';
import 'package:http/http.dart' as http;

import 'http_client_factory.dart';

/// Stateless gateway client matching YUJ Studio FastAPI routes.
class YujApiService {
  YujApiService({
    http.Client? client,
    String? baseUrl,
  })  : _client = client ?? createDefaultHttpClient(),
        baseUrl = baseUrl ??
            const String.fromEnvironment('YUJ_API_BASE_URL', defaultValue: '');

  final http.Client _client;
  final String baseUrl;
  String csrfToken = '';

  Uri _uri(String path) {
    final normalized = path.startsWith('/') ? path : '/$path';
    if (baseUrl.isEmpty) {
      return Uri.parse(normalized);
    }
    return Uri.parse('${baseUrl.replaceFirst(RegExp(r'/+$'), '')}$normalized');
  }

  Future<Map<String, dynamic>> getJson(
    String path, {
    Duration timeout = const Duration(seconds: 10),
  }) async {
    final response = await _client
        .get(
          _uri(path),
          headers: const {'Accept': 'application/json'},
        )
        .timeout(timeout);
    if (response.statusCode < 200 || response.statusCode >= 300) {
      throw ApiException(response.statusCode, 'GET $path failed');
    }
    final decoded = jsonDecode(response.body);
    if (decoded is Map<String, dynamic>) {
      return decoded;
    }
    return <String, dynamic>{'items': decoded};
  }

  Future<Map<String, dynamic>> postJson(
    String path,
    Map<String, dynamic> body, {
    String? csrfOverride,
    Duration timeout = const Duration(seconds: 12),
  }) async {
    final token = csrfOverride ?? csrfToken;
    final headers = <String, String>{
      'Accept': 'application/json',
      'Content-Type': 'application/json; charset=UTF-8',
      if (token.isNotEmpty) 'X-CSRF-Token': token,
    };
    final response = await _client
        .post(
          _uri(path),
          headers: headers,
          body: jsonEncode(body),
        )
        .timeout(timeout);
    if (response.statusCode < 200 || response.statusCode >= 300) {
      throw ApiException(response.statusCode, 'POST $path failed');
    }
    if (response.body.trim().isEmpty) return <String, dynamic>{};
    final decoded = jsonDecode(response.body);
    return decoded is Map<String, dynamic> ? decoded : <String, dynamic>{'data': decoded};
  }
}

class ApiException implements Exception {
  const ApiException(this.statusCode, this.message);

  final int statusCode;
  final String message;

  @override
  String toString() => 'ApiException($statusCode): $message';
}
