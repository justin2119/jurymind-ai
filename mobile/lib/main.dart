import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'core/router.dart';
import 'core/theme.dart';

void main() {
  runApp(const ProviderScope(child: JuryMindApp()));
}

class JuryMindApp extends ConsumerWidget {
  const JuryMindApp({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final router = ref.watch(routerProvider);
    return MaterialApp.router(
      title: 'JuryMind AI',
      debugShowCheckedModeBanner: false,
      theme: AppTheme.light(),
      darkTheme: AppTheme.dark(),
      // Dark navy is the default look; the system setting can still switch to light.
      themeMode: ThemeMode.dark,
      routerConfig: router,
    );
  }
}
