import 'package:flutter_localizations/flutter_localizations.dart' hide GlobalMaterialLocalizations;
import 'package:material_ui/material_ui.dart';
import 'package:provider/provider.dart';
import 'core/state.dart';
import 'core/theme.dart';
import 'screens/auth.dart';
import 'screens/shell.dart';

void main() {
  WidgetsFlutterBinding.ensureInitialized();
  final state = AppState()..init();
  runApp(ChangeNotifierProvider.value(value: state, child: const LawMindApp()));
}

class LawMindApp extends StatelessWidget {
  const LawMindApp({super.key});
  @override
  Widget build(BuildContext context) {
    final a = Provider.of<AppState>(context);
    return MaterialApp(
      title: 'LawMind AI',
      debugShowCheckedModeBanner: false,
      theme: buildTheme(Brightness.light),
      darkTheme: buildTheme(Brightness.dark),
      themeMode: a.mode,
      locale: Locale(a.lang),
      supportedLocales: const [Locale('ar'), Locale('en')],
      localizationsDelegates: const [
        GlobalMaterialLocalizations.delegate,
        GlobalWidgetsLocalizations.delegate,
        GlobalCupertinoLocalizations.delegate,
      ],
      home: !a.ready
          ? const Scaffold(body: Center(child: CircularProgressIndicator(color: LM.gold)))
          : (a.loggedIn ? const Shell() : const AuthScreen()),
    );
  }
}
