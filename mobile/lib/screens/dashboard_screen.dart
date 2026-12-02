import 'dart:async';
import 'dart:math' as math;
import 'dart:ui' show FontFeature;

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../core/theme.dart';
import '../models/candidate.dart';
import '../models/timer.dart';
import '../providers/session_provider.dart';
import '../providers/websocket_provider.dart';

class DashboardScreen extends ConsumerStatefulWidget {
  const DashboardScreen({super.key});

  @override
  ConsumerState<DashboardScreen> createState() => _DashboardScreenState();
}

class _DashboardScreenState extends ConsumerState<DashboardScreen> {
  Timer? _ticker;
  bool _showInsights = false;

  @override
  void initState() {
    super.initState();
    // Redraws once a second so the countdown moves between server events.
    _ticker = Timer.periodic(const Duration(seconds: 1), (_) {
      if (mounted) setState(() {});
    });
  }

  @override
  void dispose() {
    _ticker?.cancel();
    super.dispose();
  }

  /// Seconds left on the shared timer, or null when no timer belongs to the active candidate.
  int? _remainingSeconds(TimerSnapshot? timer, int? activeCandidateId) {
    if (timer == null || timer.candidateId != activeCandidateId) return null;
    if (!timer.isRunning) return timer.remainingSeconds.round();
    final sinceReceipt = DateTime.now().difference(timer.receivedAt).inMilliseconds / 1000;
    return math.max(0, timer.remainingSeconds - sinceReceipt).round();
  }

  String _format(int totalSeconds) {
    final minutes = (totalSeconds ~/ 60).toString().padLeft(2, '0');
    final seconds = (totalSeconds % 60).toString().padLeft(2, '0');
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

    final list = candidates.value ?? const <Candidate>[];
    Candidate? active;
    for (final candidate in list) {
      if (candidate.id == live.activeCandidateId) active = candidate;
    }

    final remaining = _remainingSeconds(live.timer, live.activeCandidateId);
    final timerRunning = live.timer != null && live.timer!.candidateId == live.activeCandidateId && live.timer!.isRunning;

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
                Container(
                  width: 8,
                  height: 8,
                  decoration: BoxDecoration(
                    shape: BoxShape.circle,
                    color: live.connected ? AppTheme.success : AppTheme.coral,
                  ),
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
                          Text('NOW PITCHING', style: theme.textTheme.labelMedium),
                          const SizedBox(height: 6),
                          Text(active.name, style: theme.textTheme.headlineSmall),
                          Text(active.projectName, style: theme.textTheme.bodyLarge),
                          const SizedBox(height: 20),
                          Row(
                            children: [
                              Icon(
                                Icons.timer_outlined,
                                color: timerRunning ? AppTheme.amber : AppTheme.primary,
                              ),
                              const SizedBox(width: 8),
                              Text(
                                remaining == null ? '--:--' : _format(remaining),
                                style: theme.textTheme.displaySmall?.copyWith(
                                  fontFeatures: const [FontFeature.tabularFigures()],
                                  color: timerRunning ? AppTheme.amber : theme.textTheme.displaySmall?.color,
                                ),
                              ),
                              const SizedBox(width: 12),
                              if (remaining != null)
                                Container(
                                  padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
                                  decoration: BoxDecoration(
                                    color: (timerRunning ? AppTheme.amber : AppTheme.textSecondary)
                                        .withValues(alpha: 0.15),
                                    borderRadius: BorderRadius.circular(999),
                                  ),
                                  child: Text(
                                    timerRunning ? 'Running' : 'Paused',
                                    style: theme.textTheme.labelLarge?.copyWith(
                                      color: timerRunning ? AppTheme.amber : AppTheme.textSecondary,
                                    ),
                                  ),
                                ),
                            ],
                          ),
                          const SizedBox(height: 16),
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
        _Bullets(title: 'Strengths', items: strengths, color: AppTheme.success),
        _Bullets(title: 'Weaknesses', items: weaknesses, color: AppTheme.coral),
        _Bullets(title: 'Suggested questions', items: questions, color: AppTheme.primary),
      ],
    );
  }
}

class _Bullets extends StatelessWidget {
  const _Bullets({required this.title, required this.items, required this.color});

  final String title;
  final List<String> items;
  final Color color;

  @override
  Widget build(BuildContext context) {
    if (items.isEmpty) return const SizedBox.shrink();
    final theme = Theme.of(context);
    return Padding(
      padding: const EdgeInsets.only(top: 12),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(title, style: theme.textTheme.labelLarge?.copyWith(color: color)),
          for (final item in items) Text('- $item', style: theme.textTheme.bodyMedium),
        ],
      ),
    );
  }
}
