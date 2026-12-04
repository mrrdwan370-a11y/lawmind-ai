import 'package:material_ui/material_ui.dart';
import '../core/theme.dart';
import '../widgets/common.dart';
import 'documents.dart';

Color prioColor(String p) => p == 'high' ? LM.err : p == 'medium' ? Colors.orange : LM.ok;

class CasesScreen extends StatefulWidget {
  const CasesScreen({super.key});
  @override
  State<CasesScreen> createState() => _CasesScreenState();
}

class _CasesScreenState extends State<CasesScreen> {
  Key k = UniqueKey();
  void reload() => setState(() => k = UniqueKey());

  Future<void> create() async {
    final a = app(context, listen: false);
    final title = TextEditingController(), desc = TextEditingController(), court = TextEditingController();
    String prio = 'medium';
    final ok = await showModalBottomSheet<bool>(
      context: context, isScrollControlled: true,
      builder: (_) => Directionality(
        textDirection: a.s.rtl ? TextDirection.rtl : TextDirection.ltr,
        child: StatefulBuilder(builder: (c, set) => Padding(
          padding: EdgeInsets.fromLTRB(20, 20, 20, MediaQuery.of(c).viewInsets.bottom + 20),
          child: SingleChildScrollView(child: Column(mainAxisSize: MainAxisSize.min, crossAxisAlignment: CrossAxisAlignment.stretch, children: [
            Text(a.t('new_case'), style: Theme.of(c).textTheme.titleMedium),
            const SizedBox(height: 14),
            TextField(controller: title, decoration: InputDecoration(labelText: a.t('title'))),
            const SizedBox(height: 12),
            TextField(controller: desc, minLines: 3, maxLines: 6, decoration: InputDecoration(labelText: a.t('description'))),
            const SizedBox(height: 12),
            TextField(controller: court, decoration: InputDecoration(labelText: '${a.t('court')} (${a.t('optional')})')),
            const SizedBox(height: 12),
            DropdownButtonFormField<String>(value: prio, decoration: InputDecoration(labelText: a.t('priority')), items: ['high', 'medium', 'low'].map((x) => DropdownMenuItem(value: x, child: Text(a.t(x)))).toList(), onChanged: (v) => set(() => prio = v!)),
            const SizedBox(height: 16),
            FilledButton(onPressed: () => Navigator.pop(c, true), child: Text(a.t('save'))),
          ])),
        )),
      ),
    );
    if (ok != true || title.text.trim().isEmpty) return;
    try {
      await a.api.post('cases/', {'title': title.text.trim(), 'description': desc.text.trim(), 'court': court.text.trim(), 'priority': prio});
      reload();
    } catch (e) { if (mounted) toast(context, a.err(e)); }
  }

  @override
  Widget build(BuildContext context) {
    final a = app(context);
    return Stack(children: [
      Async<List>(
        key: k,
        load: () async => (await a.api.get('cases/')) as List,
        builder: (c, cases) => RefreshIndicator(
          color: LM.gold, onRefresh: () async => reload(),
          child: ListView(padding: const EdgeInsets.fromLTRB(16, 8, 16, 100), children: [
            GoldCard(child: Row(children: [
              Expanded(child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                Text(a.t('my_cases'), style: Theme.of(context).textTheme.headlineSmall),
                Text(a.lang == 'ar' ? 'إدارة ومتابعة قضاياك' : 'Manage and track all your legal cases', style: Theme.of(context).textTheme.bodySmall),
              ])),
              Chip2('${cases.where((x) => x['status'] == 'active').length} ${a.t('active')}', LM.gold),
            ])),
            const SizedBox(height: 12),
            if (cases.isEmpty) const SizedBox(height: 40),
            if (cases.isEmpty) EmptyState(a.t('nothing_yet'), icon: Icons.folder_open),
            for (final x in cases)
              Padding(padding: const EdgeInsets.only(bottom: 12), child: GoldCard(
                onTap: () async { await Navigator.push(context, MaterialPageRoute(builder: (_) => CaseDetailScreen(id: x['id']))); reload(); },
                child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                  Row(children: [
                    if ((x['category'] ?? '') != '') Chip2(x['category'], LM.ok),
                    const Spacer(),
                    Chip2(a.t(x['priority']), prioColor(x['priority'])),
                    const SizedBox(width: 6),
                    Chip2(a.t(x['status']), LM.ok),
                  ]),
                  const SizedBox(height: 10),
                  Text(x['title'], style: const TextStyle(fontSize: 17, fontWeight: FontWeight.w700)),
                  const SizedBox(height: 4),
                  Text((x['updated_at'] as String).substring(0, 10), style: Theme.of(context).textTheme.bodySmall),
                  const SizedBox(height: 10),
                  Row(children: [
                    const Icon(Icons.description_outlined, size: 18, color: LM.gold), const SizedBox(width: 4), Text('${x['docs']} ${a.t('docs')}'),
                    const SizedBox(width: 16),
                    const Icon(Icons.analytics_outlined, size: 18, color: LM.gold), const SizedBox(width: 4), Text('${x['analyses']} ${a.t('analysis')}'),
                  ]),
                ]),
              )),
          ]),
        ),
      ),
      Positioned(bottom: 16, right: a.s.rtl ? null : 16, left: a.s.rtl ? 16 : null, child: FloatingActionButton.extended(
        backgroundColor: LM.gold, foregroundColor: LM.bg, onPressed: create, icon: const Icon(Icons.add), label: Text(a.t('new_case')))),
    ]);
  }
}

class CaseDetailScreen extends StatefulWidget {
  final int id;
  const CaseDetailScreen({super.key, required this.id});
  @override
  State<CaseDetailScreen> createState() => _CaseDetailScreenState();
}

class _CaseDetailScreenState extends State<CaseDetailScreen> {
  Key k = UniqueKey();
  Map? analysis;
  bool busy = false;
  void reload() => setState(() => k = UniqueKey());

  Future<String?> ask(String label, {String label2 = ''}) async {
    final c = TextEditingController();
    return showDialog<String>(context: context, builder: (_) => AlertDialog(
      title: Text(label), content: TextField(controller: c, autofocus: true, minLines: 1, maxLines: 4),
      actions: [TextButton(onPressed: () => Navigator.pop(context), child: Text(app(context, listen: false).t('cancel'))), FilledButton(onPressed: () => Navigator.pop(context, c.text), child: Text(app(context, listen: false).t('save')))]));
  }

  Future<void> run(Future<dynamic> Function() f) async {
    final a = app(context, listen: false);
    try { await f(); reload(); } catch (e) { if (mounted) toast(context, a.err(e)); }
  }

  Future<void> analyze() async {
    final a = app(context, listen: false);
    setState(() => busy = true);
    try { final r = await a.api.post('cases/${widget.id}/analyze/'); setState(() => analysis = r['result']); }
    catch (e) { if (mounted) toast(context, a.err(e)); }
    setState(() => busy = false);
  }

  Widget list(String title, List items, Widget Function(dynamic) b) => items.isEmpty ? const SizedBox() : Column(crossAxisAlignment: CrossAxisAlignment.start, children: [SectionTitle(title), ...items.map(b)]);

  Widget analysisView(Map r) {
    final a = app(context);
    Widget line(String t, [Color? c]) => Padding(padding: const EdgeInsets.only(bottom: 6), child: GoldCard(padding: const EdgeInsets.all(12), borderColor: c, child: Text(t, style: const TextStyle(height: 1.5))));
    return Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
      SectionTitle(a.t('analysis')),
      GoldCard(borderColor: LM.gold, child: Text(r['summary'] ?? '', style: const TextStyle(height: 1.6))),
      list(a.t('facts'), r['relevant_facts_documented'] ?? [], (e) => line('${e['date'] ?? '-'}: ${e['event']}', LM.ok)),
      list(a.t('allegations'), r['allegations_not_proven'] ?? [], (e) => line('${e['date'] ?? '-'}: ${e['event']}', Colors.orange)),
      list(a.t('missing_info'), r['missing_information'] ?? [], (e) => line('$e', LM.err)),
      list(a.t('contradictions'), r['potential_contradictions'] ?? [], (e) => line('${e['date']}: ${e['note']}')),
      list(a.t('legal_articles'), r['relevant_legal_articles'] ?? [], (e) => line('[${e['tag']}] ${e['law']} ${e['article'] != '' ? '- ${a.t('article')} ${e['article']}' : ''}\n${e['quote']}')),
      if (r['ai_analysis'] != null) ...[SectionTitle(a.t('ai_narrative')), line(r['ai_analysis'])] else if (r['ai_analysis_note'] != null) Padding(padding: const EdgeInsets.only(top: 10), child: Text(r['ai_analysis_note'], style: Theme.of(context).textTheme.bodySmall)),
      const SizedBox(height: 8),
      Text(a.t('disclaimer'), style: Theme.of(context).textTheme.bodySmall),
    ]);
  }

  @override
  Widget build(BuildContext context) {
    final a = app(context);
    return Directionality(
      textDirection: a.s.rtl ? TextDirection.rtl : TextDirection.ltr,
      child: Scaffold(
        appBar: AppBar(actions: [IconButton(icon: const Icon(Icons.delete_outline), onPressed: () async { await a.api.delete('cases/${widget.id}/'); if (context.mounted) Navigator.pop(context); })]),
        body: Async<Map>(
          key: k,
          load: () async => Map.from(await a.api.get('cases/${widget.id}/')),
          builder: (c, d) => ListView(padding: const EdgeInsets.fromLTRB(16, 0, 16, 32), children: [
            Text(d['title'], style: Theme.of(context).textTheme.headlineSmall),
            if ((d['description'] ?? '') != '') Padding(padding: const EdgeInsets.only(top: 6), child: Text(d['description'], style: const TextStyle(height: 1.6))),
            const SizedBox(height: 14),
            Row(children: [
              Expanded(child: OutlinedButton.icon(icon: const Icon(Icons.upload_file), label: Text(a.t('upload')), onPressed: () async { await Navigator.push(context, MaterialPageRoute(builder: (_) => DocumentsScreen(caseId: widget.id))); reload(); })),
              const SizedBox(width: 10),
              Expanded(child: FilledButton.icon(icon: busy ? const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2)) : const Icon(Icons.auto_awesome), label: Text(a.t('analyze')), onPressed: busy ? null : analyze)),
            ]),
            SectionTitle(a.t('parties'), trailing: IconButton(icon: const Icon(Icons.add_circle_outline, color: LM.gold), onPressed: () async {
              final n = await ask(a.t('name')); if (n != null && n.trim().isNotEmpty) run(() => a.api.post('cases/${widget.id}/parties/', {'name': n.trim()}));
            })),
            for (final p in (d['parties'] as List)) Padding(padding: const EdgeInsets.only(bottom: 6), child: GoldCard(padding: const EdgeInsets.all(12), child: Text(p['name']))),
            SectionTitle(a.t('timeline'), trailing: IconButton(icon: const Icon(Icons.add_circle_outline, color: LM.gold), onPressed: () async {
              final n = await ask('${a.t('event')} (YYYY-MM-DD: ${a.t('event')})');
              if (n == null || n.trim().isEmpty) return;
              final m = RegExp(r'^(\d{4}-\d{2}-\d{2})[:\s]+(.*)$').firstMatch(n.trim());
              run(() => a.api.post('cases/${widget.id}/events/', {'description': m?.group(2) ?? n.trim(), if (m != null) 'date': m.group(1)}));
            })),
            for (final e in (d['events'] as List)) Padding(padding: const EdgeInsets.only(bottom: 6), child: GoldCard(padding: const EdgeInsets.all(12), child: Row(children: [
              Expanded(child: Text('${e['date'] ?? '-'}: ${e['description']}')), Chip2(a.t(e['certainty']), e['certainty'] == 'documented' ? LM.ok : Colors.orange)]))),
            SectionTitle(a.t('notes'), trailing: IconButton(icon: const Icon(Icons.add_circle_outline, color: LM.gold), onPressed: () async {
              final n = await ask(a.t('notes')); if (n != null && n.trim().isNotEmpty) run(() => a.api.post('cases/${widget.id}/notes/', {'text': n.trim()}));
            })),
            for (final n in (d['notes'] as List)) Padding(padding: const EdgeInsets.only(bottom: 6), child: GoldCard(padding: const EdgeInsets.all(12), child: Text(n['text']))),
            if (analysis != null) analysisView(analysis!),
          ]),
        ),
      ),
    );
  }
}
