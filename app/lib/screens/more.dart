import 'package:file_picker/file_picker.dart';
import 'package:material_ui/material_ui.dart';
import '../core/theme.dart';
import '../widgets/common.dart';
import 'documents.dart';
import 'reports.dart';

class MoreScreen extends StatelessWidget {
  const MoreScreen({super.key});
  @override
  Widget build(BuildContext context) {
    final a = app(context);
    final u = a.user ?? {};
    Widget tile(IconData i, String t, VoidCallback f) => Padding(padding: const EdgeInsets.only(bottom: 8), child: GoldCard(padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 14), onTap: f, child: Row(children: [Icon(i, color: LM.gold), const SizedBox(width: 14), Expanded(child: Text(t)), Icon(a.s.rtl ? Icons.chevron_left : Icons.chevron_right, color: LM.text2)])));
    void push(Widget w) => Navigator.push(context, MaterialPageRoute(builder: (_) => w));
    return ListView(padding: const EdgeInsets.all(16), children: [
      GoldCard(borderColor: LM.gold.withOpacity(.5), child: Row(children: [
        CircleAvatar(radius: 28, backgroundColor: LM.gold.withOpacity(.2), child: Text(((u['full_name'] ?? u['email'] ?? '?') as String).characters.first.toUpperCase(), style: const TextStyle(color: LM.gold, fontSize: 22, fontWeight: FontWeight.w700))),
        const SizedBox(width: 14),
        Expanded(child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Text(u['full_name'] == '' || u['full_name'] == null ? u['email'] ?? '' : u['full_name'], style: Theme.of(context).textTheme.titleMedium),
          Text(u['email'] ?? '', style: Theme.of(context).textTheme.bodySmall),
          const SizedBox(height: 4), Chip2(a.t(u['role'] ?? 'lawyer'), LM.gold),
        ])),
      ])),
      const SizedBox(height: 16),
      tile(Icons.description_outlined, a.t('analyze_docs'), () => push(const DocumentsScreen())),
      tile(Icons.summarize_outlined, a.t('gen_reports'), () => push(const ReportsScreen())),
      tile(Icons.notifications_none, a.t('notifications'), () => push(const NotificationsScreen())),
      tile(Icons.workspace_premium_outlined, a.t('plan'), () => push(const PlanScreen())),
      if (a.isAdmin) tile(Icons.admin_panel_settings_outlined, a.t('admin_panel'), () => push(const AdminScreen())),
      SectionTitle(a.t('settings')),
      GoldCard(child: Column(children: [
        Row(children: [const Icon(Icons.language, color: LM.gold), const SizedBox(width: 14), Expanded(child: Text(a.t('language'))),
          SegmentedButton<String>(segments: const [ButtonSegment(value: 'ar', label: Text('عربي')), ButtonSegment(value: 'en', label: Text('EN'))], selected: {a.lang}, onSelectionChanged: (s) => a.setLang(s.first))]),
        SwitchListTile(contentPadding: EdgeInsets.zero, secondary: const Icon(Icons.dark_mode_outlined, color: LM.gold), title: Text(a.t('dark_mode')), value: a.mode == ThemeMode.dark, activeColor: LM.gold, onChanged: a.setDark),
      ])),
      const SizedBox(height: 8),
      tile(Icons.download_outlined, a.t('export_data'), () async {
        try { final d = await a.api.get('auth/export/'); if (context.mounted) showDialog(context: context, builder: (_) => AlertDialog(content: SingleChildScrollView(child: SelectableText(d.toString())))); } catch (e) { if (context.mounted) toast(context, a.err(e)); }
      }),
      tile(Icons.delete_forever_outlined, a.t('delete_account'), () async {
        final pw = TextEditingController();
        final ok = await showDialog<bool>(context: context, builder: (_) => AlertDialog(title: Text(a.t('delete_account')), content: TextField(controller: pw, obscureText: true, decoration: InputDecoration(labelText: a.t('confirm_password'))), actions: [TextButton(onPressed: () => Navigator.pop(context, false), child: Text(a.t('cancel'))), FilledButton(style: FilledButton.styleFrom(backgroundColor: LM.err), onPressed: () => Navigator.pop(context, true), child: Text(a.t('delete')))]));
        if (ok == true) { try { await a.api.post('auth/delete/', {'password': pw.text}); await a.logout(); } catch (e) { if (context.mounted) toast(context, a.err(e)); } }
      }),
      const SizedBox(height: 8),
      OutlinedButton.icon(onPressed: a.logout, icon: const Icon(Icons.logout), label: Text(a.t('logout'))),
      const SizedBox(height: 16),
      Text(a.t('disclaimer'), textAlign: TextAlign.center, style: Theme.of(context).textTheme.bodySmall),
    ]);
  }
}

class NotificationsScreen extends StatefulWidget {
  const NotificationsScreen({super.key});
  @override
  State<NotificationsScreen> createState() => _NotificationsScreenState();
}

class _NotificationsScreenState extends State<NotificationsScreen> {
  Key k = UniqueKey();
  @override
  Widget build(BuildContext context) {
    final a = app(context);
    return Directionality(
      textDirection: a.s.rtl ? TextDirection.rtl : TextDirection.ltr,
      child: Scaffold(
        appBar: AppBar(title: Text(a.t('notifications'))),
        body: Async<List>(key: k, load: () async => (await a.api.get('notifications/')) as List, builder: (c, l) => l.isEmpty ? EmptyState(a.t('nothing_yet'), icon: Icons.notifications_none) : ListView(padding: const EdgeInsets.all(16), children: [
          for (final n in l) Padding(padding: const EdgeInsets.only(bottom: 8), child: GoldCard(borderColor: n['read'] == true ? null : LM.gold, onTap: () async { await a.api.post('notifications/${n['id']}/read/'); setState(() => k = UniqueKey()); }, child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [Text(n['title'], style: const TextStyle(fontWeight: FontWeight.w700)), if ((n['body'] ?? '') != '') Text(n['body'], style: Theme.of(context).textTheme.bodySmall), Text((n['created_at'] as String).substring(0, 10), style: Theme.of(context).textTheme.bodySmall)]))),
        ])),
      ),
    );
  }
}

class PlanScreen extends StatelessWidget {
  const PlanScreen({super.key});
  @override
  Widget build(BuildContext context) {
    final a = app(context);
    return Directionality(
      textDirection: a.s.rtl ? TextDirection.rtl : TextDirection.ltr,
      child: Scaffold(
        appBar: AppBar(title: Text(a.t('plan'))),
        body: Async<List>(load: () async => [await a.api.get('subscription/'), await a.api.get('subscription/plans/')], builder: (c, d) {
          final cur = d[0], plans = d[1] as List;
          return ListView(padding: const EdgeInsets.all(16), children: [
            GoldCard(borderColor: LM.gold, child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              Text(cur['plan']['name'], style: const TextStyle(fontSize: 22, fontWeight: FontWeight.w700, color: LM.gold)),
              const SizedBox(height: 8),
              Text('${a.t('usage')}: AI ${cur['usage']['ai_question']}/${cur['plan']['ai_questions_per_month']} | ${a.t('upload')} ${cur['usage']['upload']}/${cur['plan']['uploads_per_month']}'),
            ])),
            for (final p in plans) Padding(padding: const EdgeInsets.only(top: 10), child: GoldCard(child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              Text(p['name'], style: Theme.of(context).textTheme.titleMedium),
              Text('AI ${p['ai_questions_per_month']} / ${a.t('upload')} ${p['uploads_per_month']} | ${p['max_seats']} seats', style: Theme.of(context).textTheme.bodySmall),
              Text([if (p['case_analysis'] == true) a.t('analyze_case'), if (p['document_comparison'] == true) a.t('compare'), if (p['reports'] == true) a.t('reports')].join(' | '), style: Theme.of(context).textTheme.bodySmall),
            ]))),
          ]);
        }),
      ),
    );
  }
}

class AdminScreen extends StatefulWidget {
  const AdminScreen({super.key});
  @override
  State<AdminScreen> createState() => _AdminScreenState();
}

class _AdminScreenState extends State<AdminScreen> {
  Key k = UniqueKey();
  final title = TextEditingController(), srcId = TextEditingController(), srcUrl = TextEditingController(), authority = TextEditingController();
  String category = 'civil', docType = 'law';
  bool busy = false;

  Future<void> upload() async {
    final a = app(context, listen: false);
    if (title.text.trim().isEmpty) { toast(context, a.t('law_title')); return; }
    final r = await FilePicker.pickFiles(type: FileType.custom, allowedExtensions: ['pdf', 'docx', 'txt']);
    if (r.isEmpty) return;
    final bytes = await r.first.readAsBytes();
    setState(() => busy = true);
    try {
      final res = await a.api.upload('library/admin/upload/', r.first.name, bytes, {
        'title': title.text.trim(), 'category': category, 'doc_type': docType, 'authority': authority.text, 'source_id': srcId.text, 'source_url': srcUrl.text});
      if (mounted) toast(context, '${a.t('done')}: ${res['status']}');
      title.clear();
    } catch (e) { if (mounted) toast(context, a.err(e)); }
    setState(() { busy = false; k = UniqueKey(); });
  }

  @override
  Widget build(BuildContext context) {
    final a = app(context);
    return Directionality(
      textDirection: a.s.rtl ? TextDirection.rtl : TextDirection.ltr,
      child: Scaffold(
        appBar: AppBar(title: Text(a.t('admin_panel'))),
        body: Async<List>(key: k, load: () async => [await a.api.get('admin-api/stats/'), await a.api.get('library/admin/pipeline/'), await a.api.get('library/categories/')], builder: (c, d) {
          final st = Map.from(d[0]);
          final pipe = d[1] as List;
          final cats = d[2] as List;
          return ListView(padding: const EdgeInsets.all(16), children: [
            Wrap(spacing: 8, runSpacing: 8, children: [for (final e in {'users': st['users'], a.t('docs_count'): st['documents'], a.t('verified'): st['documents_verified'], a.t('passages'): st['passages'], a.t('cases'): st['cases'], 'AI': st['conversations']}.entries) SizedBox(width: (MediaQuery.of(context).size.width - 48) / 3, child: GoldCard(padding: const EdgeInsets.all(12), child: Column(children: [Text('${e.value}', style: const TextStyle(fontSize: 22, color: LM.gold, fontWeight: FontWeight.w700)), Text('${e.key}', style: Theme.of(context).textTheme.bodySmall)])))]),
            SectionTitle(a.t('upload_law')),
            TextField(controller: title, decoration: InputDecoration(labelText: a.t('law_title'))),
            const SizedBox(height: 10),
            DropdownButtonFormField<String>(isExpanded: true, value: category, decoration: InputDecoration(labelText: a.t('category')), items: [for (final x in cats) DropdownMenuItem(value: x['slug'] as String, child: Text(a.lang == 'ar' ? x['name_ar'] : x['name_en'], overflow: TextOverflow.ellipsis))], onChanged: (v) => setState(() => category = v!)),
            const SizedBox(height: 10),
            DropdownButtonFormField<String>(value: docType, decoration: const InputDecoration(labelText: 'Type'), items: ['law', 'regulation', 'decree', 'constitution', 'judgment', 'principle', 'book', 'research'].map((x) => DropdownMenuItem(value: x, child: Text(x))).toList(), onChanged: (v) => setState(() => docType = v!)),
            const SizedBox(height: 10),
            TextField(controller: authority, decoration: InputDecoration(labelText: a.t('authority'))),
            const SizedBox(height: 10),
            TextField(controller: srcId, decoration: InputDecoration(labelText: a.t('source_id'))),
            const SizedBox(height: 10),
            TextField(controller: srcUrl, textDirection: TextDirection.ltr, decoration: InputDecoration(labelText: a.t('source_url'))),
            const SizedBox(height: 12),
            FilledButton.icon(onPressed: busy ? null : upload, icon: const Icon(Icons.upload_file), label: Text(a.t('pick_file'))),
            const SizedBox(height: 8),
            OutlinedButton.icon(onPressed: () async { final r = await a.api.post('admin-api/reindex/'); if (context.mounted) toast(context, '${r['reindexed_passages']}'); }, icon: const Icon(Icons.refresh), label: Text(a.t('rebuild_index'))),
            SectionTitle(a.t('pipeline')),
            for (final p in pipe) Padding(padding: const EdgeInsets.only(bottom: 8), child: GoldCard(padding: const EdgeInsets.all(12), child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              Text(p['title'], style: const TextStyle(fontWeight: FontWeight.w600)),
              const SizedBox(height: 6),
              Wrap(spacing: 6, children: [Chip2(p['status'], p['status'] == 'ready' ? LM.ok : p['status'] == 'failed' ? LM.err : Colors.orange), Chip2('${p['passages']} ${a.t('passages')}', LM.gold), Chip2(p['verified'] == true ? a.t('verified') : a.t('unverified'), p['verified'] == true ? LM.ok : Colors.orange)]),
              if ((p['error'] ?? '') != '') Text(p['error'], style: const TextStyle(color: LM.err, fontSize: 12)),
              Row(children: [
                TextButton(onPressed: () async { await a.api.post('library/admin/verify/${p['id']}/', {'verified': !(p['verified'] == true)}); setState(() => k = UniqueKey()); }, child: Text(a.t('verify'))),
                TextButton(onPressed: () async { await a.api.post('library/admin/verify/${p['id']}/', {'repeal_status': 'repealed'}); setState(() => k = UniqueKey()); }, child: Text(a.t('mark_repealed'))),
              ]),
            ]))),
          ]);
        }),
      ),
    );
  }
}
