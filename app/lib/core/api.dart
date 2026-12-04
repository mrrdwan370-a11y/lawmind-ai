import 'dart:convert';
import 'dart:typed_data';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:http/http.dart' as http;
import 'package:shared_preferences/shared_preferences.dart';

const defaultApi = String.fromEnvironment('API_URL', defaultValue: 'http://10.0.2.2:8000');

class ApiError implements Exception {
  final int status;
  final String code;
  ApiError(this.status, this.code);
  @override
  String toString() => code;
}

class Api {
  String baseUrl = defaultApi;
  String? access, refresh;
  final _store = const FlutterSecureStorage();
  void Function()? onLoggedOut;

  Future<void> load() async {
    final p = await SharedPreferences.getInstance();
    baseUrl = p.getString('api_url') ?? defaultApi;
    try {
      access = await _store.read(key: 'access');
      refresh = await _store.read(key: 'refresh');
    } catch (_) {}
  }

  Future<void> setBase(String url) async {
    baseUrl = url.trim().replaceAll(RegExp(r'/+$'), '');
    (await SharedPreferences.getInstance()).setString('api_url', baseUrl);
  }

  Future<void> saveTokens(String a, String r) async {
    access = a;
    refresh = r;
    try {
      await _store.write(key: 'access', value: a);
      await _store.write(key: 'refresh', value: r);
    } catch (_) {}
  }

  Future<void> clear() async {
    access = refresh = null;
    try {
      await _store.deleteAll();
    } catch (_) {}
  }

  Uri _u(String path, [Map<String, String>? q]) =>
      Uri.parse('$baseUrl/api/v1/$path').replace(queryParameters: q);

  Map<String, String> get _h => {
        'Content-Type': 'application/json',
        if (access != null) 'Authorization': 'Bearer $access',
      };

  Future<bool> _refresh() async {
    if (refresh == null) return false;
    try {
      final r = await http.post(_u('auth/refresh/'),
          headers: {'Content-Type': 'application/json'}, body: jsonEncode({'refresh': refresh}));
      if (r.statusCode == 200) {
        final d = jsonDecode(r.body);
        await saveTokens(d['access'], d['refresh'] ?? refresh!);
        return true;
      }
    } catch (_) {}
    return false;
  }

  Future<http.Response> _send(Future<http.Response> Function() f, {bool retry = true}) async {
    http.Response r;
    try {
      r = await f().timeout(const Duration(seconds: 60));
    } catch (_) {
      throw ApiError(0, 'network_error');
    }
    if (r.statusCode == 401 && retry && refresh != null) {
      if (await _refresh()) return _send(f, retry: false);
      await clear();
      onLoggedOut?.call();
    }
    return r;
  }

  dynamic _parse(http.Response r) {
    if (r.statusCode >= 200 && r.statusCode < 300) {
      if (r.body.isEmpty) return null;
      return jsonDecode(utf8.decode(r.bodyBytes));
    }
    String code = 'error_${r.statusCode}';
    try {
      final d = jsonDecode(utf8.decode(r.bodyBytes));
      if (d is Map && d['detail'] != null) code = d['detail'].toString();
      else if (d is Map && d.isNotEmpty) code = d.values.first.toString();
    } catch (_) {}
    throw ApiError(r.statusCode, code);
  }

  Future<dynamic> get(String p, [Map<String, String>? q]) async =>
      _parse(await _send(() => http.get(_u(p, q), headers: _h)));
  Future<dynamic> post(String p, [Object? body]) async =>
      _parse(await _send(() => http.post(_u(p), headers: _h, body: jsonEncode(body ?? {}))));
  Future<dynamic> patch(String p, Object body) async =>
      _parse(await _send(() => http.patch(_u(p), headers: _h, body: jsonEncode(body))));
  Future<dynamic> delete(String p) async =>
      _parse(await _send(() => http.delete(_u(p), headers: _h)));

  Future<dynamic> upload(String p, String filename, Uint8List bytes, [Map<String, String>? fields]) async {
    final r = await _send(() async {
      final req = http.MultipartRequest('POST', _u(p));
      if (access != null) req.headers['Authorization'] = 'Bearer $access';
      req.fields.addAll(fields ?? {});
      req.files.add(http.MultipartFile.fromBytes('file', bytes, filename: filename));
      return http.Response.fromStream(await req.send());
    });
    return _parse(r);
  }

  Future<Uint8List> postBytes(String p, Object body) async {
    final r = await _send(() => http.post(_u(p), headers: _h, body: jsonEncode(body)));
    if (r.statusCode != 200) _parse(r);
    return r.bodyBytes;
  }
}
