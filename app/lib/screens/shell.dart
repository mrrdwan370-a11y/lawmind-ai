import 'package:material_ui/material_ui.dart';
import '../widgets/common.dart';
import 'assistant.dart';
import 'cases.dart';
import 'home.dart';
import 'library.dart';
import 'more.dart';

class Shell extends StatefulWidget {
  const Shell({super.key});
  @override
  State<Shell> createState() => ShellState();
}

class ShellState extends State<Shell> {
  int idx = 0;
  String? pendingQuestion;

  void go(int i, {String? question}) => setState(() {
        idx = i;
        pendingQuestion = question;
      });

  @override
  Widget build(BuildContext context) {
    final a = app(context);
    final pages = [
      HomeScreen(go: go),
      const LibraryScreen(),
      AssistantScreen(key: ValueKey('ai-$pendingQuestion'), initialQuestion: pendingQuestion),
      const CasesScreen(),
      const MoreScreen(),
    ];
    return Directionality(
      textDirection: a.s.rtl ? TextDirection.rtl : TextDirection.ltr,
      child: Scaffold(
        body: SafeArea(bottom: false, child: IndexedStack(index: idx, children: pages)),
        bottomNavigationBar: NavigationBar(
          selectedIndex: idx,
          onDestinationSelected: (i) => go(i),
          destinations: [
            NavigationDestination(icon: const Icon(Icons.dashboard_outlined), selectedIcon: const Icon(Icons.dashboard), label: a.t('home')),
            NavigationDestination(icon: const Icon(Icons.menu_book_outlined), selectedIcon: const Icon(Icons.menu_book), label: a.t('library')),
            NavigationDestination(icon: const Icon(Icons.auto_awesome_outlined), selectedIcon: const Icon(Icons.auto_awesome), label: a.t('assistant')),
            NavigationDestination(icon: const Icon(Icons.folder_open), selectedIcon: const Icon(Icons.folder), label: a.t('cases')),
            NavigationDestination(icon: const Icon(Icons.more_horiz), selectedIcon: const Icon(Icons.more_horiz), label: a.t('more')),
          ],
        ),
      ),
    );
  }
}
