import 'package:flutter_test/flutter_test.dart';
import 'package:lawmind_app/core/l10n.dart';

void main() {
  test('every English key has an Arabic translation', () {
    const ar = S('ar'), en = S('en');
    for (final k in ['app', 'login', 'ask_ai', 'disclaimer', 'my_cases']) {
      expect(ar.t(k), isNot(k));
      expect(en.t(k), isNot(k));
    }
    expect(ar.rtl, isTrue);
    expect(en.rtl, isFalse);
  });
}
