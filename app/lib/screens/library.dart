import 'package:material_ui/material_ui.dart';
import '../core/theme.dart';
import '../widgets/common.dart';

class LibraryScreen extends StatefulWidget {
  final String? initialQuery;
  final bool standalone, focusSearch;
  final String? docType;
  const LibraryScreen({super.key, this.initialQuery, this.standalone = false, this.focusSearch = false, this.docType});
  @override
  State<LibraryScreen> createState() => _LibraryScreenState();
}

class _LibraryScreenState extends State<LibraryScreen> {
  final q = TextEditingController();
  String? category;
  bool repealed = false;
  Future<dynamic>? results;
  Key cov = UniqueKey();

  @override
  void initState() {
    super.initState();
    if (widget.initialQuery != null) {
      q.text = widget.initialQuery!;
      WidgetsBinding.instance.addPostFrameCallback((_) => run());
    }
  }

  void run() {
    if (q.text.trim().isEmpty) return;
    final a = app(context, listen: false).api;
    setState(() => results = a.get('library/search/', {
          'q': q.text.trim(),
          if (category != null) 'category': category!,
          if (widget.docType != null) 'doc_type': widget.docType!,
          if (repealed) 'include_repealed': '1',
        }));
  }

  Widget resultCard(Map r) {
    final a = app(context);
    return Padding(
      padding: const EdgeInsets.only(bottom: 10),
      child: GoldCard(
        onTap: () => Navigator.push(context, MaterialPageRoute(builder: (_) => DocumentViewScreen(id: r['document_id'], highlightPassage: r['passage_id']))),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Text(r['document_title'], style: const TextStyle(fontWeight: FontWeight.w700)),
          const SizedBox(height: 4),
          Wrap(spacing: 6, runSpacing: 4, children: [
            if ((r['article_number'] ?? '') != '') Chip2('${a.t('article')} ${r['article_number']}', LM.gold),
            Chip2(a.t(r['repeal_status'] ?? 'unknown'), repealColor(r['repeal_status'] ?? 'unknown')),
            Chip2(r['source_verified'] == true ? a.t('verified') : a.t('unverified'), r['source_verified'] == true ? LM.ok : Colors.orange),
          ]),
          const SizedBox(height: 8),
          Text(r['text'], maxLines: 4, overflow: TextOverflow.ellipsis, style: const TextStyle(height: 1.6)),
        ]),
      ),
    );
  }

  Widget body() {
    final a = app(context);
    return ListView(padding: const EdgeInsets.fromLTRB(16, 8, 16, 24), children: [
      Text(a.t('legal_library'), style: Theme.of(context).textTheme.headlineSmall),
      const SizedBox(height: 12),
      TextField(
        controller: q, autofocus: widget.focusSearch, textInputAction: TextInputAction.search, onSubmitted: (_) => run(),
        decoration: InputDecoration(hintText: a.t('search_hint'), prefixIcon: const Icon(Icons.search, color: LM.gold), suffixIcon: IconButton(icon: const Icon(Icons.arrow_forward, color: LM.gold), onPressed: run)),
      ),
      const SizedBox(height: 8),
      Row(children: [
        Expanded(child: Async<List>(load: () async => (await app(context, listen: false).api.get('library/categories/')) as List, builder: (c, cats) => DropdownButtonFormField<String?>(
              isExpanded: true, value: category, decoration: InputDecoration(labelText: a.t('category'), contentPadding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8)),
              items: [DropdownMenuItem(value: null, child: Text(a.t('all'))), for (final x in cats) DropdownMenuItem(value: x['slug'] as String, child: Text(a.lang == 'ar' ? x['name_ar'] : x['name_en'], overflow: TextOverflow.ellipsis))],
              onChanged: (v) { setState(() => category = v); run(); },
            ))),
      ]),
      SwitchListTile(contentPadding: EdgeInsets.zero, dense: true, title: Text(a.t('include_repealed'), style: const TextStyle(fontSize: 13)), value: repealed, activeColor: LM.gold, onChanged: (v) { setState(() => repealed = v); run(); }),
      if (results != null)
        FutureBuilder(
          future: results,
          builder: (c, s) {
            if (s.connectionState != ConnectionState.done) return const Loading();
            if (s.hasError) return ErrorState(a.err(s.error!), run);
            final list = (s.data as Map)['results'] as List;
            if (list.isEmpty) return EmptyState(a.t('no_results'), icon: Icons.search_off);
            return Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              Padding(padding: const EdgeInsets.symmetric(vertical: 8), child: Text('${list.length} ${a.t('results')}', style: Theme.of(context).textTheme.bodySmall)),
              for (final r in list) resultCard(r),
            ]);
          },
        )
      else ...[
        SectionTitle(a.t('coverage')),
        Async<Map>(key: cov, load: () async => Map.from(await app(context, listen: false).api.get('library/coverage/')), builder: (c, d) {
          final cats = (d['categories'] as List);
          if ((d['total_documents'] ?? 0) == 0) return GoldCard(child: Text(a.lang == 'ar' ? 'المكتبة فارغة حاليًا. يرفع المسؤول التشريعات والكتب المرخصة من لوحة المسؤول، وتظهر هنا تغطية حقيقية فقط.' : 'The library is empty. An admin uploads laws and licensed books from the admin panel; only real coverage is shown here.', style: const TextStyle(height: 1.6)));
          return Column(children: [
            for (final x in cats)
              Padding(padding: const EdgeInsets.only(bottom: 6), child: GoldCard(padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10), onTap: () { setState(() => category = x['slug']); }, child: Row(children: [
                Expanded(child: Text(a.lang == 'ar' ? x['name_ar'] : x['name_en'])),
                Text('${x['documents']} ${a.t('docs_count')}', style: TextStyle(color: x['documents'] == 0 ? LM.text2 : LM.gold, fontSize: 12)),
                if (x['documents'] > 0) Padding(padding: const EdgeInsetsDirectional.only(start: 6), child: Text('(${x['verified']} ${a.t('verified')})', style: const TextStyle(fontSize: 11, color: LM.ok))),
              ]))),
          ]);
        }),
      ],
    ]);
  }

  @override
  Widget build(BuildContext context) {
    final a = app(context);
    if (!widget.standalone) return body();
    return Directionality(textDirection: a.s.rtl ? TextDirection.rtl : TextDirection.ltr, child: Scaffold(appBar: AppBar(), body: body()));
  }
}

class DocumentViewScreen extends StatefulWidget {
  final int id;
  final int? highlightPassage;
  const DocumentViewScreen({super.key, required this.id, this.highlightPassage});
  @override
  State<DocumentViewScreen> createState() => _DocumentViewScreenState();
}

class _DocumentViewScreenState extends State<DocumentViewScreen> {
  final Set<int> saved = {};
  @override
  Widget build(BuildContext context) {
    final a = app(context);
    return Directionality(
      textDirection: a.s.rtl ? TextDirection.rtl : TextDirection.ltr,
      child: Scaffold(
        appBar: AppBar(),
        body: Async<Map>(
          load: () async => Map.from(await a.api.get('library/documents/${widget.id}/')),
          builder: (c, d) => ListView(padding: const EdgeInsets.all(16), children: [
            Text(d['title'], style: Theme.of(context).textTheme.headlineSmall),
            const SizedBox(height: 8),
            Wrap(spacing: 6, runSpacing: 6, children: [
              Chip2(a.t(d['repeal_status']), repealColor(d['repeal_status'])),
              Chip2(d['source_verified'] == true ? a.t('verified') : a.t('unverified'), d['source_verified'] == true ? LM.ok : Colors.orange),
              if ((d['category_name_ar'] ?? '') != '') Chip2(a.lang == 'ar' ? d['category_name_ar'] : d['category_name'], LM.gold),
              if (d['is_demo'] == true) const Chip2('DEMO', Colors.purple),
            ]),
            const SizedBox(height: 10),
            if ((d['authority'] ?? '') != '') Text('${a.t('authority')}: ${d['authority']}', style: Theme.of(context).textTheme.bodySmall),
            if ((d['source_id'] ?? '') != '' || (d['source_url'] ?? '') != '') Text('${a.t('source')}: ${d['source_url'] != '' ? d['source_url'] : d['source_id']}', style: Theme.of(context).textTheme.bodySmall),
            if ((d['amendment_history'] ?? '') != '') Text(d['amendment_history'], style: Theme.of(context).textTheme.bodySmall),
            const Divider(height: 28),
            for (final p in (d['passages'] as List))
              Container(
                margin: const EdgeInsets.only(bottom: 10),
                padding: const EdgeInsets.all(14),
                decoration: BoxDecoration(
                    color: p['id'] == widget.highlightPassage ? LM.gold.withOpacity(.12) : Theme.of(context).cardColor,
                    borderRadius: BorderRadius.circular(14),
                    border: Border.all(color: p['id'] == widget.highlightPassage ? LM.gold : LM.border)),
                child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                  Row(children: [
                    if ((p['article_number'] ?? '') != '') Chip2('${a.t('article')} ${p['article_number']}', LM.gold),
                    const Spacer(),
                    IconButton(
                      icon: Icon(saved.contains(p['id']) ? Icons.bookmark : Icons.bookmark_border, color: LM.gold),
                      onPressed: () async {
                        try {
                          await a.api.post('library/bookmarks/', {'passage_id': p['id']});
                          setState(() => saved.add(p['id']));
                          if (context.mounted) toast(context, a.t('bookmarked'));
                        } catch (e) { if (context.mounted) toast(context, a.err(e)); }
                      },
                    ),
                  ]),
                  SelectableText(p['text'], style: const TextStyle(height: 1.8)),
                ]),
              ),
          ]),
        ),
      ),
    );
  }
}
