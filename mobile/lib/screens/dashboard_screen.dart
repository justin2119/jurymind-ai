import 'dart:async';
import 'dart:ui' show FontFeature;

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../models/candidate.dart';
import '../providers/session_provider.dart';
import '../providers/websocket_provider.dart';

class DashboardScreen extends ConsumerStatefulWidget {
  const DashboardScreen({super.key});

  @override
  ConsumerState<DashboardScreen> createState() => _DashboardScreenState();
}

class _DashboardScreenState extends ConsumerState<DashboardScreen> {
  Timer? _ticker;
  int _elapsedSeconds = 0;
  int? _timedCandidateId;
  bool _showInsights = false;

  @override
  void dispose() {
    _ticker?.cancel();
    super.dispose();
  }

  /// Local timer that restarts whenever a new candidate becomes active. The backend emits no timer events.
  void _syncTimer(int? activeId) {
    if (activeId == _timedCandidateId) return;
    _timedCandidateId = activeId;
    _elapsedSeconds = 0;
    _ticker?.cancel();
    if (activeId != null) {
      _ticker = Timer.periodic(const Duration(seconds: 1), (_) {
        if (mounted) setState(() => _elapsedSeconds++);
      });
    }
  }

  String _formatElapsed() {
    final minutes = (_elapsedSeconds ~/ 60).toString().padLeft(2, '0');
    final seconds = (_elapsedSeconds % 60).toString().padLeft(2, '0');
    return '$minutes:$seconds';
  }

  @override
  Widget build(BuildContext context) {
    final jury = ref.watch(juryContextProvider);
    if (jury == null) return const SizedBox.shrink();
    final sessionId = jury.session.id;
    final live = ref.watch(liveSessionProvider(sessionId));
    final candidates = ref.watch(candidatesProvider(sessionId));
    final theme = Theme.of(context);

    _syncTimer(live.activeCandidateId);

    final list = candidates.valueOrNull ?? const <Candidate>[];
    Candidate? active;
    for (final candidate in list) {
      if (candidate.id == live.activeCandidateId) active = candidate;
    }

    return Scaffold(
      appBar: AppBar(
        title: Text(jury.session.title),
        actions: [
          IconButton(
            tooltip: 'Pitch queue',
            icon: const Icon(Icons.list_alt),
            onPressed: () => context.push('/candidates'),
          ),
          IconButton(
            tooltip: 'Leave session',
            icon: const Icon(Icons.logout),
            onPressed: () => ref.read(juryContextProvider.notifier).leave(),
          ),
        ],
      ),
      body: RefreshIndicator(
        onRefresh: () async => ref.refresh(candidatesProvider(sessionId).future),
        child: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            Row(
              children: [
                Icon(
                  live.connected ? Icons.wifi : Icons.wifi_off,
                  size: 18,
                  color: live.connected ? Colors.green : theme.colorScheme.error,
                ),
                const SizedBox(width: 8),
                Text(
                  live.connected ? 'Live' : 'Reconnecting...',
                  style: theme.textTheme.labelLarge,
                ),
              ],
            ),
            const SizedBox(height: 12),
            Card(
              child: Padding(
                padding: const EdgeInsets.all(20),
                child: active == null
                    ? Text(
                        'No candidate is pitching right now.',
                        style: theme.textTheme.bodyLarge,
                      )
                    : Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text('Now pitching', style: theme.textTheme.labelMedium),
                          const SizedBox(height: 4),
                          Text(active.name, style: theme.textTheme.headlineSmall),
                          Text(active.projectName, style: theme.textTheme.bodyLarge),
                          const SizedBox(height: 16),
                          Row(
                            children: [
                              Icon(Icons.timer_outlined, color: theme.colorScheme.primary),
                              const SizedBox(width: 8),
                              Text(
                                _formatElapsed(),
                                style: theme.textTheme.displaySmall?.copyWith(
                                  fontFeatures: const [FontFeature.tabularFigures()],
                                ),
                              ),
                            ],
                          ),
                          const SizedBox(height: 12),
                          FilledButton.tonal(
                            onPressed: () => context.push('/evaluate/${active!.id}'),
                            child: const Text('Score this pitch'),
                          ),
                        ],
                      ),
              ),
            ),
            const SizedBox(height: 12),
            Card(
              child: Padding(
                padding: const EdgeInsets.all(16),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    SegmentedButton<bool>(
                      segments: const [
                        ButtonSegment(value: false, label: Text('Transcript')),
                        ButtonSegment(value: true, label: Text('AI insights')),
                      ],
                      selected: {_showInsights},
                      onSelectionChanged: (values) => setState(() => _showInsights = values.first),
                    ),
                    const SizedBox(height: 12),
                    if (_showInsights)
                      _InsightsView(insight: live.insight)
                    else
                      Text(
                        live.transcript.isEmpty ? 'Waiting for the pitch to start...' : live.transcript,
                        style: theme.textTheme.bodyMedium,
                      ),
                  ],
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _InsightsView extends StatelessWidget {
  const _InsightsView({required this.insight});

  final Map<String, dynamic>? insight;

  @override
  Widget build(BuildContext context) {
    final data = insight;
    if (data == null) return const Text('No AI insights yet for this pitch.');
    final summary = data['executive_summary'] as String? ?? '';
    final strengths = List<String>.from(data['key_strengths'] as List? ?? const []);
    final weaknesses = List<String>.from(data['key_weaknesses'] as List? ?? const []);
    final questions = List<String>.from(data['suggested_questions'] as List? ?? const []);
    final theme = Theme.of(context);
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(summary, style: theme.textTheme.bodyMedium),
        _Bullets(title: 'Strengths', items: strengths),
        _Bullets(title: 'Weaknesses', items: weaknesses),
        _Bullets(title: 'Suggested questions', items: questions),
      ],
    );
  }
}

class _Bullets extends StatelessWidget {
  const _Bullets({required this.title, required this.items});

  final String title;
  final List<String> items;

  @override
  Widget build(BuildContext context) {
    if (items.isEmpty) return const SizedBox.shrink();
    final theme = Theme.of(context);
    return Padding(
      padding: const EdgeInsets.only(top: 12),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(title, style: theme.textTheme.labelLarge),
          for (final item in items) Text('- $item', style: theme.textTheme.bodyMedium),
        ],
      ),
    );
  }
}
