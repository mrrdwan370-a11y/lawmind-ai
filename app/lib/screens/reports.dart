import 'dart:io';
import 'package:material_ui/material_ui.dart';
import 'package:open_filex/open_filex.dart';
import 'package:path_provider/path_provider.dart';
import '../widgets/common.dart';

class ReportsScreen extends StatefulWidget {
  const ReportsScreen({super.key});
  @override
  State<ReportsScreen> createState() => _ReportsScreenState();
}

class _ReportsScreenState extends State<ReportsScreen> {
  String kind = 'research', lang = 'ar', fmt = 'pdf', source = 'query';
  int? caseId;
  final q = TextEditingController();
  bool busy = false;

  Future<void> generate() async {
    final a = app(context, listen: false);
    setState(() => busy = true);
    try {
      final body = {'kind': kind, 'lang': lang, 'fmt': fmt, if (source == 'query') 'query': q.text.trim() else 'case_id': caseId};
      final bytes = await a.api.postBytes('reports/generate/', body);
      final dir = await getApplicationDocumentsDirectory();
      final f = File('${dir.path}/lawmind-$kind-${DateTime.now().millisecondsSinceEpoch}.$fmt');
      await f.writeAsBytes(bytes);
      if (mounted) toast(context, a.t('report_ready'));
      await OpenFilex.open(f.path);
    } catch (e) { if (mounted) toast(context, a.err(e)); }
    if (mounted) setState(() => busy = false);
  }

  @override
  Widget build(BuildContext context) {
    final a = app(context);
    const kinds = ['research', 'case_analysis', 'contract_analysis', 'memorandum', 'opinion', 'comparison', 'document_summary', 'evidence_analysis'];
    const names = {
      'research': ['تقرير بحث قانوني', 'Legal research report'], 'case_analysis': ['تقرير تحليل قضية', 'Case analysis report'],
      'contract_analysis': ['تحليل عقد', 'Contract analysis'], 'memorandum': ['مذكرة قانونية (مسودة)', 'Legal memorandum draft'],
      'opinion': ['رأي قانوني (مسودة)', 'Legal opinion draft'], 'comparison': ['مقارنة قانونية', 'Legal comparison'],
      'document_summary': ['ملخص مستند', 'Document summary'], 'evidence_analysis': ['تحليل أدلة', 'Evidence analysis'],
    };
    return Directionality(
      textDirection: a.s.rtl ? TextDirection.rtl : TextDirection.ltr,
      child: Scaffold(
        appBar: AppBar(title: Text(a.t('reports'))),
        body: ListView(padding: const EdgeInsets.all(16), children: [
          DropdownButtonFormField<String>(value: kind, decoration: InputDecoration(labelText: a.t('report_type')), items: kinds.map((k) => DropdownMenuItem(value: k, child: Text(names[k]![a.lang == 'ar' ? 0 : 1]))).toList(), onChanged: (v) => setState(() => kind = v!)),
          const SizedBox(height: 12),
          DropdownButtonFormField<String>(value: source, decoration: InputDecoration(labelText: a.t('report_source')), items: [DropdownMenuItem(value: 'query', child: Text(a.t('by_query'))), DropdownMenuItem(value: 'case', child: Text(a.t('by_case')))], onChanged: (v) => setState(() => source = v!)),
          const SizedBox(height: 12),
          if (source == 'query') TextField(controller: q, decoration: InputDecoration(labelText: a.t('query')))
          else Async<List>(load: () async => (await a.api.get('cases/')) as List, builder: (c, cs) => DropdownButtonFormField<int>(value: caseId, decoration: InputDecoration(labelText: a.t('my_cases')), items: [for (final x in cs) DropdownMenuItem(value: x['id'] as int, child: Text(x['title']))], onChanged: (v) => setState(() => caseId = v))),
          const SizedBox(height: 12),
          Row(children: [
            Expanded(child: DropdownButtonFormField<String>(value: lang, decoration: InputDecoration(labelText: a.t('language')), items: const [DropdownMenuItem(value: 'ar', child: Text('العربية')), DropdownMenuItem(value: 'en', child: Text('English'))], onChanged: (v) => setState(() => lang = v!))),
            const SizedBox(width: 10),
            Expanded(child: DropdownButtonFormField<String>(value: fmt, decoration: InputDecoration(labelText: a.t('format')), items: const [DropdownMenuItem(value: 'pdf', child: Text('PDF')), DropdownMenuItem(value: 'docx', child: Text('DOCX'))], onChanged: (v) => setState(() => fmt = v!))),
          ]),
          const SizedBox(height: 18),
          FilledButton.icon(onPressed: busy ? null : generate, icon: busy ? const SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2)) : const Icon(Icons.summarize), label: Text(a.t('generate'))),
          const SizedBox(height: 14),
          Text(a.t('draft_notice'), style: Theme.of(context).textTheme.bodySmall),
        ]),
      ),
    );
  }
}
