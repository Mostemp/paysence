import 'dart:convert';
import 'package:http/http.dart' as http;

class ApiException implements Exception {
  final String message;
  final String code;
  ApiException(this.message, [this.code = 'API_ERROR']);

  @override
  String toString() => message;
}

class PaysenceApiClient {
  String baseUrl;
  String? token;
  String userName = 'Trader';

  PaysenceApiClient({
    this.baseUrl = 'http://127.0.0.1:5000',
    this.token,
  });

  Map<String, String> get _headers => {
        'Content-Type': 'application/json',
        if (token != null) 'Authorization': 'Bearer $token',
      };

  Uri _uri(String path) {
    final cleaned = baseUrl.endsWith('/') ? baseUrl.substring(0, baseUrl.length - 1) : baseUrl;
    return Uri.parse('$cleaned$path');
  }

  dynamic _decode(http.Response res) {
    final body = res.body.isNotEmpty ? jsonDecode(res.body) : {};
    if (res.statusCode >= 200 && res.statusCode < 300) {
      return body;
    }
    if (body is Map<String, dynamic> && body.containsKey('error')) {
      throw ApiException(body['error'].toString(), body['code']?.toString() ?? 'API_ERROR');
    }
    throw ApiException('Request failed (${res.statusCode})');
  }

  Future<bool> checkHealth() async {
    final res = await http.get(_uri('/api/health')).timeout(const Duration(seconds: 5));
    return res.statusCode == 200;
  }

  Future<void> register({
    required String name,
    required String phone,
    required String password,
  }) async {
    final res = await http
        .post(
          _uri('/api/auth/register'),
          headers: {'Content-Type': 'application/json'},
          body: jsonEncode({'name': name, 'phone': phone, 'password': password}),
        )
        .timeout(const Duration(seconds: 8));
    final data = _decode(res) as Map<String, dynamic>;
    token = data['token'] as String;
    userName = (data['user']?['name'] as String?) ?? name;
  }

  Future<void> login({
    required String phone,
    required String password,
  }) async {
    final res = await http
        .post(
          _uri('/api/auth/login'),
          headers: {'Content-Type': 'application/json'},
          body: jsonEncode({'phone': phone, 'password': password}),
        )
        .timeout(const Duration(seconds: 8));
    final data = _decode(res) as Map<String, dynamic>;
    token = data['token'] as String;
    userName = (data['user']?['name'] as String?) ?? 'Trader';
  }

  Future<Map<String, dynamic>> importSampleData() async {
    final res = await http
        .post(
          _uri('/api/transactions/import'),
          headers: _headers,
          body: jsonEncode({'sample_data': true, 'replace_existing': true}),
        )
        .timeout(const Duration(seconds: 20));
    return _decode(res) as Map<String, dynamic>;
  }

  Future<Map<String, dynamic>> importCsvText(String csvText) async {
    final res = await http
        .post(
          _uri('/api/transactions/import'),
          headers: _headers,
          body: jsonEncode({'csv_text': csvText, 'replace_existing': false}),
        )
        .timeout(const Duration(seconds: 20));
    return _decode(res) as Map<String, dynamic>;
  }

  Future<List<Map<String, dynamic>>> getTransactions({String? category}) async {
    final query = (category != null && category.isNotEmpty) ? '?category=${Uri.encodeQueryComponent(category)}' : '';
    final res = await http.get(_uri('/api/transactions$query'), headers: _headers).timeout(const Duration(seconds: 10));
    final data = _decode(res) as Map<String, dynamic>;
    return List<Map<String, dynamic>>.from(data['transactions'] as List);
  }

  Future<void> updateCategory(int txId, String category) async {
    final res = await http
        .patch(
          _uri('/api/transactions/$txId/category'),
          headers: _headers,
          body: jsonEncode({'category': category}),
        )
        .timeout(const Duration(seconds: 8));
    _decode(res);
  }

  Future<Map<String, dynamic>> getForecast() async {
    final res = await http.get(_uri('/api/forecast'), headers: _headers).timeout(const Duration(seconds: 12));
    return _decode(res) as Map<String, dynamic>;
  }

  Future<List<Map<String, dynamic>>> getAlerts({String? status}) async {
    final query = (status != null && status.isNotEmpty) ? '?status=$status' : '';
    final res = await http.get(_uri('/api/alerts$query'), headers: _headers).timeout(const Duration(seconds: 10));
    final data = _decode(res) as Map<String, dynamic>;
    return List<Map<String, dynamic>>.from(data['alerts'] as List);
  }

  Future<void> resolveAlert(int alertId) async {
    final res = await http.post(_uri('/api/alerts/$alertId/resolve'), headers: _headers).timeout(const Duration(seconds: 8));
    _decode(res);
  }

  Future<Map<String, dynamic>> getLatestAdvice() async {
    final res = await http.get(_uri('/api/advice/latest'), headers: _headers).timeout(const Duration(seconds: 15));
    return _decode(res) as Map<String, dynamic>;
  }
}
