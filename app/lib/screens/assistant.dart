import 'package:material_ui/material_ui.dart';
import '../core/theme.dart';
import '../widgets/common.dart';

class AssistantScreen extends StatefulWidget {
  final String? initialQuestion;
  const AssistantScreen({super.key, this.initialQuestion});
  @override
  State<AssistantScreen> createState() => _AssistantScreenState();
}

class _AssistantScreenState extends State<AssistantScreen> {
  final input = TextEditingController();
  final scroll = ScrollController();
  final List<Map<String, dynamic>> msgs = [];
  int? convId;
  bool busy = false;

  @override
  void initState() {
    super.initState();
    if (widget.initialQuestion != null) WidgetsBinding.instance.addPostFrameCallback((_) => send(widget.initialQuestion!));
  }

  Future<void> send(String q) async {
    q = q.trim();
    if (q.isEmpty || busy) return;
    final a = app(context, listen: false);
    setState(() { msgs.add({'role': 'user', 'content': q}); busy = true; });
    input.clear();
    _down();
    try {
      final r = await a.api.post('assistant/ask/', {'question': q, if (convId != null) 'conversation_id': convId});
      convId = r['conversation_id'];
      setState(() => msgs.add(Map<String, dynamic>.from(r['message'])));
    } catch (e) {
      setState(() => msgs.add({'role': 'error', 'content': a.err(e)}));
    }
    setState(() => busy = false);
    _down();
  }

  void _down() => WidgetsBinding.instance.addPostFrameCallback((_) {
        if (scroll.hasClients) scroll.animateTo(scroll.position.maxScrollExtent + 200, duration: const Duration(milliseconds: 250), curve: Curves.easeOut);
      });

  Future<void> consent() async {
    final a = app(context, listen: false);
    final on = a.user?['ai_consent'] == true;
    final ok = await showDialog<bool>(
        context: context,
        builder: (_) => AlertDialog(
              title: Text(a.t('ai_consent_title')),
              content: Text(a.t('ai_consent_body')),
              actions: [
                TextButton(onPressed: () => Navigator.pop(context), child: Text(a.t('cancel'))),
                FilledButton(onPressed: () => Navigator.pop(context, !on), child: Text(on ? a.t('delete') : a.t('save'))),
              ],
            ));
    if (ok == null) return;
    try {
      await a.api.post('auth/consent/', {'ai_consent': ok});
      await a.refreshUser();
    } catch (e) { if (mounted) toast(context, a.err(e)); }
  }

  Widget bubble(Map<String, dynamic> m) {
    final a = app(context);
    final user = m['role'] == 'user';
    final err = m['role'] == 'error';
    final cites = (m['citations'] as List?) ?? [];
    return Align(
      alignment: user ? AlignmentDirectional.centerEnd : AlignmentDirectional.centerStart,
      child: Container(
        margin: const EdgeInsets.only(bottom: 12),
        constraints: BoxConstraints(maxWidth: MediaQuery.of(context).size.width * .88),
        padding: const EdgeInsets.all(14),
        decoration: BoxDecoration(
          color: user ? LM.gold.withOpacity(.16) : (err ? LM.err.withOpacity(.12) : Theme.of(context).cardColor),
          borderRadius: BorderRadius.circular(18),
          border: Border.all(color: user ? LM.gold.withOpacity(.5) : LM.border),
        ),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          if (!user && !err && m['mode'] != null) Padding(padding: const EdgeInsets.only(bottom: 8), child: Chip2(a.t('mode_${m['mode']}'), m['mode'] == 'llm' ? LM.ok : (m['mode'] == 'no_sources' ? LM.err : LM.gold))),
          SelectableText(m['content'] ?? '', style: const TextStyle(height: 1.65)),
          if (cites.isNotEmpty) ...[
            const Divider(height: 22),
            Text(a.t('sources'), style: const TextStyle(color: LM.gold, fontWeight: FontWeight.w700)),
            const SizedBox(height: 6),
            for (final c in cites)
              Padding(
                padding: const EdgeInsets.only(bottom: 6),
                child: InkWell(
                  onTap: () => showModalBottomSheet(context: context, isScrollControlled: true, builder: (_) => _CiteSheet(c: Map<String, dynamic>.from(c))),
                  child: Row(children: [
                    Chip2(c['tag'], LM.gold),
                    const SizedBox(width: 8),
                    Expanded(child: Text('${c['law']}${(c['article'] ?? '') != '' ? ' - ${a.t('article')} ${c['article']}' : ''}', maxLines: 2, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 12))),
                    if (c['repeal_status'] == 'repealed' || c['repeal_status'] == 'amended') Chip2(a.t(c['repeal_status']), repealColor(c['repeal_status'])),
                    if (c['verified'] != true) const Padding(padding: EdgeInsetsDirectional.only(start: 4), child: Icon(Icons.warning_amber, size: 16, color: Colors.orange)),
                  ]),
                ),
              ),
          ],
        ]),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final a = app(context);
    return Column(children: [
      Padding(
        padding: const EdgeInsets.fromLTRB(16, 8, 8, 0),
        child: Row(children: [
          Expanded(child: Text(a.t('assistant'), style: Theme.of(context).textTheme.headlineSmall)),
          IconButton(onPressed: consent, tooltip: a.t('ai_consent_title'), icon: Icon(a.user?['ai_consent'] == true ? Icons.verified_user : Icons.shield_outlined, color: a.user?['ai_consent'] == true ? LM.ok : LM.text2)),
          IconButton(onPressed: () => setState(() { msgs.clear(); convId = null; }), tooltip: a.t('new_chat'), icon: const Icon(Icons.add_comment_outlined)),
        ]),
      ),
      Expanded(
        child: msgs.isEmpty
            ? ListView(padding: const EdgeInsets.all(20), children: [
                const SizedBox(height: 30),
                Center(child: Container(width: 90, height: 90, decoration: BoxDecoration(shape: BoxShape.circle, border: Border.all(color: LM.gold, width: 2), color: LM.gold.withOpacity(.08)), child: const Icon(Icons.auto_awesome, size: 42, color: LM.gold))),
                const SizedBox(height: 18),
                Text(a.t('ask_ai'), textAlign: TextAlign.center, style: Theme.of(context).textTheme.headlineSmall),
                const SizedBox(height: 6),
                Text(a.t('disclaimer'), textAlign: TextAlign.center, style: Theme.of(context).textTheme.bodySmall),
              ])
            : ListView(controller: scroll, padding: const EdgeInsets.all(16), children: [
                for (final m in msgs) bubble(m),
                if (busy) Padding(padding: const EdgeInsets.all(8), child: Row(children: [const SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2, color: LM.gold)), const SizedBox(width: 10), Text(a.t('thinking'), style: Theme.of(context).textTheme.bodySmall)])),
              ]),
      ),
      Container(
        padding: const EdgeInsets.fromLTRB(12, 8, 12, 12),
        child: Row(children: [
          Expanded(child: TextField(controller: input, minLines: 1, maxLines: 4, textInputAction: TextInputAction.send, onSubmitted: send, decoration: InputDecoration(hintText: a.t('type_question')))),
          const SizedBox(width: 8),
          IconButton.filled(
              style: IconButton.styleFrom(backgroundColor: LM.gold, foregroundColor: LM.bg, minimumSize: const Size(50, 50)),
              onPressed: busy ? null : () => send(input.text),
              icon: Icon(Icons.send, textDirection: a.s.rtl ? TextDirection.ltr : TextDirection.ltr)),
        ]),
      ),
    ]);
  }
}

class _CiteSheet extends StatelessWidget {
  final Map<String, dynamic> c;
  const _CiteSheet({required this.c});
  @override
  Widget build(BuildContext context) {
    final a = app(context);
    Widget row(String k, String? v) => (v == null || v.isEmpty) ? const SizedBox() : Padding(padding: const EdgeInsets.only(bottom: 6), child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [SizedBox(width: 110, child: Text(k, style: Theme.of(context).textTheme.bodySmall)), Expanded(child: Text(v))]));
    return Directionality(
      textDirection: a.s.rtl ? TextDirection.rtl : TextDirection.ltr,
      child: SingleChildScrollView(
        padding: const EdgeInsets.all(20),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Text(c['law'] ?? '', style: Theme.of(context).textTheme.titleMedium),
          const SizedBox(height: 12),
          row(a.t('article'), c['article']?.toString()),
          row(a.t('page'), c['page']?.toString()),
          row(a.t('authority'), c['authority']),
          row(a.t('date'), c['publication_date']),
          row(a.t('source'), c['source']),
          row('', '${a.t(c['repeal_status'] ?? 'unknown')} | ${c['verified'] == true ? a.t('verified') : a.t('unverified')}'),
          const Divider(),
          SelectableText(c['quote'] ?? '', style: const TextStyle(height: 1.7)),
        ]),
      ),
    );
  }
}
