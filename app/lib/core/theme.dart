import 'package:material_ui/material_ui.dart';

class LM {
  static const bg = Color(0xFF0B1120);
  static const bg2 = Color(0xFF111827);
  static const card = Color(0xFF172033);
  static const gold = Color(0xFFD4AF37);
  static const gold2 = Color(0xFFC5A059);
  static const text = Color(0xFFF8FAFC);
  static const text2 = Color(0xFF94A3B8);
  static const ok = Color(0xFF22C55E);
  static const err = Color(0xFFEF4444);
  static const border = Color(0xFF2A3550);
}

ThemeData buildTheme(Brightness b) {
  final dark = b == Brightness.dark;
  final bg = dark ? LM.bg : const Color(0xFFF7F5EF);
  final card = dark ? LM.card : Colors.white;
  final text = dark ? LM.text : const Color(0xFF111827);
  final text2 = dark ? LM.text2 : const Color(0xFF64748B);
  final gold = dark ? LM.gold : const Color(0xFF9A7B1C);
  final scheme = ColorScheme(
    brightness: b,
    primary: gold,
    onPrimary: dark ? LM.bg : Colors.white,
    secondary: LM.gold2,
    onSecondary: LM.bg,
    error: LM.err,
    onError: Colors.white,
    surface: card,
    onSurface: text,
  );
  OutlineInputBorder ob(Color c) => OutlineInputBorder(
      borderRadius: BorderRadius.circular(14), borderSide: BorderSide(color: c));
  return ThemeData(
    useMaterial3: true,
    colorScheme: scheme,
    scaffoldBackgroundColor: bg,
    fontFamily: 'NotoArabic',
    canvasColor: dark ? LM.bg2 : Colors.white,
    cardColor: card,
    dividerColor: dark ? LM.border : const Color(0xFFE5E7EB),
    appBarTheme: AppBarTheme(
        backgroundColor: bg, elevation: 0, foregroundColor: text, centerTitle: false,
        titleTextStyle: TextStyle(fontFamily: 'NotoArabic', fontSize: 20, fontWeight: FontWeight.w700, color: text)),
    textTheme: TextTheme(
      headlineSmall: TextStyle(color: text, fontWeight: FontWeight.w700),
      titleMedium: TextStyle(color: text, fontWeight: FontWeight.w600),
      bodyMedium: TextStyle(color: text, height: 1.5),
      bodySmall: TextStyle(color: text2, height: 1.4),
    ),
    inputDecorationTheme: InputDecorationTheme(
      filled: true,
      fillColor: card,
      border: ob(dark ? LM.border : const Color(0xFFE5E7EB)),
      enabledBorder: ob(dark ? LM.border : const Color(0xFFE5E7EB)),
      focusedBorder: ob(gold),
      labelStyle: TextStyle(color: text2),
      hintStyle: TextStyle(color: text2),
    ),
    filledButtonTheme: FilledButtonThemeData(
        style: FilledButton.styleFrom(
            backgroundColor: gold, foregroundColor: dark ? LM.bg : Colors.white,
            minimumSize: const Size(0, 50),
            shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
            textStyle: const TextStyle(fontWeight: FontWeight.w700, fontSize: 15))),
    outlinedButtonTheme: OutlinedButtonThemeData(
        style: OutlinedButton.styleFrom(
            foregroundColor: gold, side: BorderSide(color: gold.withOpacity(.6)),
            minimumSize: const Size(0, 46),
            shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)))),
    navigationBarTheme: NavigationBarThemeData(
      backgroundColor: dark ? LM.bg2 : Colors.white,
      indicatorColor: gold.withOpacity(.18),
      labelTextStyle: WidgetStatePropertyAll(TextStyle(fontSize: 11, color: text2, fontFamily: 'NotoArabic')),
    ),
    snackBarTheme: const SnackBarThemeData(behavior: SnackBarBehavior.floating),
  );
}
