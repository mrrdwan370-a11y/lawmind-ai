import 'package:material_ui/material_ui.dart';
import '../core/theme.dart';
import '../widgets/common.dart';
import 'documents.dart';
import 'library.dart';
import 'more.dart';
import 'reports.dart';

class HomeScreen extends StatefulWidget {
  final void Function(int, {String? question}) go;
  const HomeScreen({super.key, required this.go});
  @override
  State<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends State<HomeScreen> {
  final q = TextEditingController();
  Key k = UniqueKey();

  Future<Map<String, dynamic>> load() async {
    final a = app(context, listen: false).api;
    Future<dynamic> safe(Future<dynamic> f, dynamic d) async { try { return await f; } catch (_) { return d; } }
    final r = await Future.wait([
      safe(a.get('cases/'), []),
      safe(a.get('library/recent-searches/'), []),
      safe(a.get('library/recent-documents/'), []),
      safe(a.get('library/bookmarks/'), []),
      safe(a.get('notifications/'), []),
      safe(a.get('library/coverage/'), {}),
      safe(a.get('assistant/conversations/'), []),
    ]);
    return {'cases': r[0], 'searches': r[1], 'docs': r[2], 'marks': r[3], 'notes': r[4], 'coverage': r[5], 'convs': r[6]};
  }

  Widget shortcut(IconData i, String label, VoidCallback onTap) => SizedBox(
        width: (MediaQuery.of(context).size.width - 32 - 30) / 4,
        child: InkWell(
          borderRadius: BorderRadius.circular(16),
          onTap: onTap,
          child: Padding(
            padding: const EdgeInsets.symmetric(vertical: 8),
            child: Column(children: [
              Container(
                width: 54, height: 54,
                decoration: BoxDecoration(color: LM.gold.withOpacity(.12), borderRadius: BorderRadius.circular(16), border: Border.all(color: LM.gold.withOpacity(.35))),
                child: Icon(i, color: LM.gold, size: 26),
              ),
              const SizedBox(height: 6),
              Text(label, textAlign: TextAlign.center, maxLines: 2, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 11, height: 1.25)),
            ]),
          ),
        ),
      );

  void push(Widget w) => Navigator.push(context, MaterialPageRoute(builder: (_) => w));

  @override
  Widget build(BuildContext context) {
    final a = app(context);
    final name = (a.user?['full_name'] ?? '').toString().split(' ').first;
    return Async<Map<String, dynamic>>(
      key: k,
      load: load,
      builder: (c, d) {
        final cases = (d['cases'] as List);
        final active = cases.where((x) => x['status'] == 'active').length;
        final notes = d['notes'] as List;
        final upd = notes.where((n) => n['kind'] == 'legislation_update').toList();
        final cov = d['coverage'] as Map;
        return RefreshIndicator(
          color: LM.gold,
          onRefresh: () async => setState(() => k = UniqueKey()),
          child: ListView(padding: const EdgeInsets.fromLTRB(16, 12, 16, 24), children: [
            Row(children: [
              Expanded(
                  child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                Text('${a.t('welcome')}${name.isEmpty ? '' : '، $name'}', style: Theme.of(context).textTheme.headlineSmall),
                Text(a.t('tagline'), style: Theme.of(context).textTheme.bodySmall),
              ])),
              IconButton(
                  onPressed: () => push(const NotificationsScreen()),
                  icon: Badge(isLabelVisible: notes.any((n) => n['read'] == false), child: const Icon(Icons.notifications_none))),
            ]),
            const SizedBox(height: 14),
            TextField(
              controller: q,
              textInputAction: TextInputAction.search,
              onSubmitted: (v) { if (v.trim().isNotEmpty) push(LibraryScreen(initialQuery: v.trim(), standalone: true)); },
              decoration: InputDecoration(hintText: a.t('search_hint'), prefixIcon: const Icon(Icons.search, color: LM.gold)),
            ),
            const SizedBox(height: 14),
            GoldCard(
              borderColor: LM.gold.withOpacity(.5),
              onTap: () => widget.go(2),
              child: Row(children: [
                Container(padding: const EdgeInsets.all(12), decoration: BoxDecoration(color: LM.gold.withOpacity(.14), shape: BoxShape.circle), child: const Icon(Icons.auto_awesome, color: LM.gold)),
                const SizedBox(width: 14),
                Expanded(child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                  Text(a.t('ask_ai'), style: Theme.of(context).textTheme.titleMedium),
                  Text(a.t('type_question'), style: Theme.of(context).textTheme.bodySmall),
                ])),
                Icon(a.s.rtl ? Icons.arrow_back_ios_new : Icons.arrow_forward_ios, size: 16, color: LM.gold),
              ]),
            ),
            const SizedBox(height: 10),
            Row(children: [
              Expanded(child: GoldCard(onTap: () => widget.go(3), child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                Text('${cases.length}', style: const TextStyle(fontSize: 26, fontWeight: FontWeight.w700, color: LM.gold)),
                Text(a.t('my_cases'), style: Theme.of(context).textTheme.bodySmall),
                Text('${a.t('active')}: $active', style: const TextStyle(fontSize: 11, color: LM.ok)),
              ]))),
              const SizedBox(width: 10),
              Expanded(child: GoldCard(onTap: () => widget.go(1), child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                Text('${cov['total_documents'] ?? 0}', style: const TextStyle(fontSize: 26, fontWeight: FontWeight.w700, color: LM.gold)),
                Text(a.t('legal_library'), style: Theme.of(context).textTheme.bodySmall),
                Text('${cov['total_passages'] ?? 0} ${a.t('passages')}', style: const TextStyle(fontSize: 11, color: LM.text2)),
              ]))),
            ]),
            SectionTitle(a.t('home')),
            Wrap(spacing: 0, runSpacing: 4, children: [
              shortcut(Icons.auto_awesome, a.t('ask_ai'), () => widget.go(2)),
              shortcut(Icons.gavel, a.t('search_laws'), () => push(const LibraryScreen(standalone: true, focusSearch: true))),
              shortcut(Icons.psychology_alt_outlined, a.t('analyze_case'), () => widget.go(3)),
              shortcut(Icons.description_outlined, a.t('analyze_docs'), () => push(const DocumentsScreen())),
              shortcut(Icons.account_balance, a.t('search_decisions'), () => push(const LibraryScreen(standalone: true, focusSearch: true, docType: 'judgment'))),
              shortcut(Icons.menu_book_outlined, a.t('legal_library'), () => widget.go(1)),
              shortcut(Icons.summarize_outlined, a.t('gen_reports'), () => push(const ReportsScreen())),
              shortcut(Icons.folder_open, a.t('my_cases'), () => widget.go(3)),
            ]),
            SectionTitle(a.t('recent_questions')),
            if ((d['searches'] as List).isEmpty && (d['convs'] as List).isEmpty) GoldCard(child: Text(a.t('nothing_yet'), style: Theme.of(context).textTheme.bodySmall))
            else ...[
              for (final cv in (d['convs'] as List).take(3))
                Padding(padding: const EdgeInsets.only(bottom: 8), child: GoldCard(onTap: () => widget.go(2, question: null), child: Row(children: [const Icon(Icons.chat_bubble_outline, size: 18, color: LM.gold), const SizedBox(width: 10), Expanded(child: Text(cv['title'] ?? '', maxLines: 1, overflow: TextOverflow.ellipsis))]))),
              for (final s in (d['searches'] as List).take(3))
                Padding(padding: const EdgeInsets.only(bottom: 8), child: GoldCard(onTap: () => push(LibraryScreen(initialQuery: s, standalone: true)), child: Row(children: [const Icon(Icons.search, size: 18, color: LM.gold), const SizedBox(width: 10), Expanded(child: Text(s, maxLines: 1, overflow: TextOverflow.ellipsis))]))),
            ],
            SectionTitle(a.t('recent_docs')),
            if ((d['docs'] as List).isEmpty) GoldCard(child: Text(a.t('nothing_yet'), style: Theme.of(context).textTheme.bodySmall))
            else for (final x in (d['docs'] as List).take(3))
              Padding(padding: const EdgeInsets.only(bottom: 8), child: GoldCard(onTap: () => push(DocumentViewScreen(id: x['id'])), child: Row(children: [const Icon(Icons.menu_book, size: 18, color: LM.gold), const SizedBox(width: 10), Expanded(child: Text(x['title'], maxLines: 1, overflow: TextOverflow.ellipsis))]))),
            SectionTitle(a.t('saved_refs')),
            if ((d['marks'] as List).isEmpty) GoldCard(child: Text(a.t('nothing_yet'), style: Theme.of(context).textTheme.bodySmall))
            else for (final x in (d['marks'] as List).take(3))
              Padding(padding: const EdgeInsets.only(bottom: 8), child: GoldCard(child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                Text('${x['document_title']} ${x['article_number'] != '' ? '- ${a.t('article')} ${x['article_number']}' : ''}', style: const TextStyle(fontWeight: FontWeight.w600)),
                Text(x['text'], maxLines: 2, overflow: TextOverflow.ellipsis, style: Theme.of(context).textTheme.bodySmall),
              ]))),
            SectionTitle(a.t('updates')),
            if (upd.isEmpty) GoldCard(child: Text(a.t('nothing_yet'), style: Theme.of(context).textTheme.bodySmall))
            else for (final n in upd.take(3))
              Padding(padding: const EdgeInsets.only(bottom: 8), child: GoldCard(child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [Text(n['title'], style: const TextStyle(fontWeight: FontWeight.w600)), if ((n['body'] ?? '') != '') Text(n['body'], style: Theme.of(context).textTheme.bodySmall)]))),
            const SizedBox(height: 16),
            Text(a.t('disclaimer'), textAlign: TextAlign.center, style: Theme.of(context).textTheme.bodySmall),
          ]),
        );
      },
    );
  }
}
