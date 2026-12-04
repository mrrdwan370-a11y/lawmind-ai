import 'package:material_ui/material_ui.dart';
import '../core/theme.dart';
import '../widgets/common.dart';

class AuthScreen extends StatefulWidget {
  const AuthScreen({super.key});
  @override
  State<AuthScreen> createState() => _AuthScreenState();
}

class _AuthScreenState extends State<AuthScreen> {
  bool register = false, busy = false, obscure = true;
  final email = TextEditingController(), pw = TextEditingController(), name = TextEditingController();
  String role = 'lawyer';
  String? error;

  Future<void> submit() async {
    final a = app(context, listen: false);
    setState(() { busy = true; error = null; });
    try {
      if (register) {
        await a.register(email.text.trim(), pw.text, name.text.trim(), role);
      } else {
        await a.login(email.text.trim(), pw.text);
      }
    } catch (e) {
      setState(() => error = a.err(e));
    }
    if (mounted) setState(() => busy = false);
  }

  Future<void> serverDialog() async {
    final a = app(context, listen: false);
    final c = TextEditingController(text: a.api.baseUrl);
    await showDialog(
        context: context,
        builder: (_) => AlertDialog(
              title: Text(a.t('server')),
              content: TextField(controller: c, textDirection: TextDirection.ltr, decoration: const InputDecoration(hintText: 'https://...')),
              actions: [
                TextButton(onPressed: () => Navigator.pop(context), child: Text(a.t('cancel'))),
                FilledButton(
                    onPressed: () async {
                      await a.api.setBase(c.text);
                      if (context.mounted) Navigator.pop(context);
                    },
                    child: Text(a.t('save'))),
              ],
            ));
  }

  @override
  Widget build(BuildContext context) {
    final a = app(context);
    return Directionality(
      textDirection: a.s.rtl ? TextDirection.rtl : TextDirection.ltr,
      child: Scaffold(
        body: SafeArea(
          child: Center(
            child: SingleChildScrollView(
              padding: const EdgeInsets.all(24),
              child: ConstrainedBox(
                constraints: const BoxConstraints(maxWidth: 440),
                child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
                  Row(mainAxisAlignment: MainAxisAlignment.end, children: [
                    TextButton(onPressed: () => a.setLang(a.lang == 'ar' ? 'en' : 'ar'), child: Text(a.lang == 'ar' ? 'English' : 'العربية')),
                    IconButton(onPressed: serverDialog, icon: const Icon(Icons.dns_outlined), tooltip: a.t('server')),
                  ]),
                  const SizedBox(height: 12),
                  Center(
                    child: Container(
                      width: 84, height: 84,
                      decoration: BoxDecoration(
                          borderRadius: BorderRadius.circular(24),
                          color: LM.card,
                          border: Border.all(color: LM.gold, width: 1.4)),
                      child: const Icon(Icons.balance, size: 44, color: LM.gold),
                    ),
                  ),
                  const SizedBox(height: 18),
                  Text(a.t('app'), textAlign: TextAlign.center, style: Theme.of(context).textTheme.headlineSmall?.copyWith(color: LM.gold, fontSize: 30)),
                  const SizedBox(height: 6),
                  Text(a.t('tagline'), textAlign: TextAlign.center, style: Theme.of(context).textTheme.bodySmall),
                  const SizedBox(height: 32),
                  if (register) ...[
                    TextField(controller: name, decoration: InputDecoration(labelText: a.t('full_name'))),
                    const SizedBox(height: 14),
                  ],
                  TextField(controller: email, keyboardType: TextInputType.emailAddress, textDirection: TextDirection.ltr,
                      decoration: InputDecoration(labelText: a.t('email'))),
                  const SizedBox(height: 14),
                  TextField(
                    controller: pw, obscureText: obscure, textDirection: TextDirection.ltr,
                    decoration: InputDecoration(labelText: a.t('password'),
                        suffixIcon: IconButton(icon: Icon(obscure ? Icons.visibility_off : Icons.visibility), onPressed: () => setState(() => obscure = !obscure))),
                    onSubmitted: (_) => submit(),
                  ),
                  if (register) ...[
                    const SizedBox(height: 14),
                    DropdownButtonFormField<String>(
                      value: role,
                      decoration: InputDecoration(labelText: a.t('role')),
                      items: ['lawyer', 'student', 'researcher'].map((r) => DropdownMenuItem(value: r, child: Text(a.t(r)))).toList(),
                      onChanged: (v) => setState(() => role = v!),
                    ),
                  ],
                  if (error != null) Padding(padding: const EdgeInsets.only(top: 12), child: Text(error!, style: const TextStyle(color: LM.err))),
                  const SizedBox(height: 22),
                  FilledButton(
                      onPressed: busy ? null : submit,
                      child: busy ? const SizedBox(height: 20, width: 20, child: CircularProgressIndicator(strokeWidth: 2)) : Text(a.t(register ? 'register' : 'login'))),
                  const SizedBox(height: 10),
                  TextButton(
                      onPressed: () => setState(() { register = !register; error = null; }),
                      child: Text('${a.t(register ? 'have_account' : 'no_account')} ${a.t(register ? 'login' : 'register')}')),
                  const SizedBox(height: 10),
                  Text(a.t('disclaimer'), textAlign: TextAlign.center, style: Theme.of(context).textTheme.bodySmall),
                ]),
              ),
            ),
          ),
        ),
      ),
    );
  }
}
