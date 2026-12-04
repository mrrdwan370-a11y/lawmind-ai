import 'package:file_picker/file_picker.dart';
import 'package:material_ui/material_ui.dart';
import '../core/theme.dart';
import '../widgets/common.dart';

class DocumentsScreen extends StatefulWidget {
  final int? caseId;
  const DocumentsScreen({super.key, this.caseId});
  @override
  State<DocumentsScreen> createState() => _DocumentsScreenState();
}

class _DocumentsScreenState extends State<DocumentsScreen> {
  Key k = UniqueKey();
  final Set<int> sel = {};
  bool busy = false;
  void reload() => setState(() => k = UniqueKey());

  Future<void> pick() async {
    final a = app(context, listen: false);
    final r = await FilePicker.pickFiles(type: FileType.custom, allowedExtensions: ['pdf', 'docx', 'txt', 'jpg', 'jpeg', 'png']);
    if (r.isEmpty) return;
    setState(() => busy = true);
    for (final f in r) {
      try { await a.api.upload('documents/', f.name, await f.readAsBytes(), {if (widget.caseId != null) 'case': '${widget.caseId}'}); }
      catch (e) { if (mounted) toast(context, '${f.name}: ${a.err(e)}'); }
    }
    setState(() => busy = false);
    reload();
  }

  Future<void> compare() async {
    final a = app(context, listen: false);
    final ids = sel.toList();
    try {
      final r = Map.from(await a.api.post('documents/compare/', {'a': ids[0], 'b': ids[1]}));
      if (!mounted) return;
      showModalBottomSheet(context: context, isScrollControlled: true, builder: (_) => Directionality(
        textDirection: a.s.rtl ? TextDirection.rtl : TextDirection.ltr,
        child: ListView(padding: const EdgeInsets.all(20), children: [
          Text(a.t('compare'), style: Theme.of(context).textTheme.titleMedium),
          if (r['similarity'] != null) Text('${(r['similarity'] * 100).round()}%', style: const TextStyle(color: LM.gold, fontSize: 24)),
          for (final d in (r['differences'] as List)) Padding(padding: const EdgeInsets.only(top: 8), child: GoldCard(padding: const EdgeInsets.all(10), child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Text('${d['change']}', style: const TextStyle(color: LM.gold, fontSize: 11)),
            if ((d['a'] as List).isNotEmpty) Text('A: ${(d['a'] as List).join(' / ')}', style: const TextStyle(color: LM.err)),
            if ((d['b'] as List).isNotEmpty) Text('B: ${(d['b'] as List).join(' / ')}', style: const TextStyle(color: LM.ok)),
          ]))),
          const SizedBox(height: 10),
          Text('${a.t('missing_clauses')} A: ${(r['clauses_missing_in_a'] as List).join(', ')}', style: Theme.of(context).textTheme.bodySmall),
          Text('${a.t('missing_clauses')} B: ${(r['clauses_missing_in_b'] as List).join(', ')}', style: Theme.of(context).textTheme.bodySmall),
        ])));
    } catch (e) { if (mounted) toast(context, a.err(e)); }
  }

  @override
  Widget build(BuildContext context) {
    final a = app(context);
    return Directionality(
      textDirection: a.s.rtl ? TextDirection.rtl : TextDirection.ltr,
      child: Scaffold(
        appBar: AppBar(title: Text(a.t('documents')), actions: [
          if (sel.length == 2) TextButton.icon(onPressed: compare, icon: const Icon(Icons.compare_arrows), label: Text(a.t('compare'))),
        ]),
        floatingActionButton: FloatingActionButton.extended(backgroundColor: LM.gold, foregroundColor: LM.bg, onPressed: busy ? null : pick, icon: busy ? const SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2)) : const Icon(Icons.upload_file), label: Text(a.t('pick_file'))),
        body: Async<List>(
          key: k,
          load: () async => (await a.api.get('documents/', {if (widget.caseId != null) 'case': '${widget.caseId}'})) as List,
          builder: (c, docs) => docs.isEmpty ? EmptyState(a.t('nothing_yet'), icon: Icons.description_outlined) : ListView(padding: const EdgeInsets.fromLTRB(16, 4, 16, 100), children: [
            Padding(padding: const EdgeInsets.only(bottom: 8), child: Text(a.t('compare_pick'), style: Theme.of(context).textTheme.bodySmall)),
            for (final d in docs) Padding(padding: const EdgeInsets.only(bottom: 10), child: GoldCard(
              onTap: () async { await Navigator.push(context, MaterialPageRoute(builder: (_) => DocAnalysisScreen(id: d['id'], name: d['name']))); reload(); },
              child: Row(children: [
                Checkbox(value: sel.contains(d['id']), activeColor: LM.gold, onChanged: (v) => setState(() { v == true ? sel.add(d['id']) : sel.remove(d['id']); if (sel.length > 2) sel.remove(sel.first); })),
                const Icon(Icons.description, color: LM.gold), const SizedBox(width: 10),
                Expanded(child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                  Text(d['name'], maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontWeight: FontWeight.w600)),
                  if (d['status'] == 'needs_ocr') Text(a.t('needs_ocr'), style: const TextStyle(color: Colors.orange, fontSize: 12)),
                  if (d['suspicious_instructions'] == true) Text(a.t('suspicious'), style: const TextStyle(color: LM.err, fontSize: 12)),
                ])),
              ]),
            )),
          ]),
        ),
      ),
    );
  }
}

class DocAnalysisScreen extends StatelessWidget {
  final int id;
  final String name;
  const DocAnalysisScreen({super.key, required this.id, required this.name});
  @override
  Widget build(BuildContext context) {
    final a = app(context);
    Widget group(String title, List items) => items.isEmpty ? const SizedBox() : Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
      SectionTitle(title), Wrap(spacing: 6, runSpacing: 6, children: [for (final i in items) Chip2('$i', LM.gold)])]);
    return Directionality(
      textDirection: a.s.rtl ? TextDirection.rtl : TextDirection.ltr,
      child: Scaffold(
        appBar: AppBar(title: Text(name, overflow: TextOverflow.ellipsis), actions: [IconButton(icon: const Icon(Icons.delete_outline), onPressed: () async { await a.api.delete('documents/$id/'); if (context.mounted) Navigator.pop(context); })]),
        body: Async<Map>(
          load: () async => Map.from(await a.api.get('documents/$id/analyze/')),
          builder: (c, d) {
            final e = Map.from(d['entities'] ?? {});
            return ListView(padding: const EdgeInsets.all(16), children: [
              if (d['suspicious_instructions'] == true) GoldCard(borderColor: LM.err, child: Text(a.t('suspicious'))),
              GoldCard(child: Text(d['summary_excerpt'] ?? '', maxLines: 8, overflow: TextOverflow.ellipsis, style: const TextStyle(height: 1.6))),
              group(a.t('dates'), e['dates'] ?? []), group(a.t('amounts'), e['amounts'] ?? []), group(a.t('names'), e['names'] ?? []),
              group(a.t('references'), e['legal_references'] ?? []), group(a.t('missing_clauses'), d['missing_clauses'] ?? []),
              if ((d['linked_references'] as List).isNotEmpty) ...[SectionTitle(a.t('legal_articles')), for (final r in d['linked_references']) for (final m in r['library_matches']) Padding(padding: const EdgeInsets.only(bottom: 6), child: GoldCard(padding: const EdgeInsets.all(10), child: Text('${r['reference']} -> ${m['law']} ${m['article']}')))],
              const SizedBox(height: 12),
              Text(e['signature_note'] ?? '', style: Theme.of(context).textTheme.bodySmall),
            ]);
          },
        ),
      ),
    );
  }
}
