import 'package:material_ui/material_ui.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'api.dart';
import 'l10n.dart';

class AppState extends ChangeNotifier {
  final api = Api();
  String lang = 'ar';
  ThemeMode mode = ThemeMode.dark;
  Map<String, dynamic>? user;
  bool ready = false;

  S get s => S(lang);
  String t(String k) => s.t(k);
  bool get loggedIn => user != null;
  bool get isAdmin => user?['role'] == 'admin';

  Future<void> init() async {
    final p = await SharedPreferences.getInstance();
    lang = p.getString('lang') ?? 'ar';
    mode = (p.getString('theme') ?? 'dark') == 'light' ? ThemeMode.light : ThemeMode.dark;
    await api.load();
    api.onLoggedOut = () {
      user = null;
      notifyListeners();
    };
    if (api.access != null) {
      try {
        user = Map<String, dynamic>.from(await api.get('auth/me/'));
      } catch (_) {}
    }
    ready = true;
    notifyListeners();
  }

  Future<void> setLang(String l) async {
    lang = l;
    (await SharedPreferences.getInstance()).setString('lang', l);
    try {
      if (loggedIn) await api.patch('auth/me/', {'language': l});
    } catch (_) {}
    notifyListeners();
  }

  Future<void> setDark(bool d) async {
    mode = d ? ThemeMode.dark : ThemeMode.light;
    (await SharedPreferences.getInstance()).setString('theme', d ? 'dark' : 'light');
    notifyListeners();
  }

  Future<void> _auth(Map d) async {
    await api.saveTokens(d['access'], d['refresh']);
    user = Map<String, dynamic>.from(d['user']);
    notifyListeners();
  }

  Future<void> login(String email, String pw) async =>
      _auth(await api.post('auth/login/', {'email': email, 'password': pw}));

  Future<void> register(String email, String pw, String name, String role) async =>
      _auth(await api.post('auth/register/', {'email': email, 'password': pw, 'full_name': name, 'role': role, 'language': lang}));

  Future<void> refreshUser() async {
    user = Map<String, dynamic>.from(await api.get('auth/me/'));
    notifyListeners();
  }

  Future<void> logout() async {
    await api.clear();
    user = null;
    notifyListeners();
  }

  String err(Object e) {
    if (e is ApiError) {
      final k = e.code;
      final tr = s.t(k);
      return tr == k ? '${t('error')}: $k' : tr;
    }
    return t('error');
  }
}
