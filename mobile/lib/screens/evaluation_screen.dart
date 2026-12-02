import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../core/constants.dart';
import '../core/network.dart';
import '../models/criteria.dart';
import '../models/evaluation.dart';
import '../providers/scoring_provider.dart';
import '../providers/session_provider.dart';

class EvaluationScreen extends ConsumerStatefulWidget {
  const EvaluationScreen({super.key, required this.candidateId});

  final int candidateId;

  @override
  ConsumerState<EvaluationScreen> createState() => _EvaluationScreenState();
}

class _EvaluationScreenState extends ConsumerState<EvaluationScreen> {
  bool _submitting = false;
  String? _message;

  Future<void> _submit() async {
    final jury = ref.read(juryContextProvider);
    if (jury == null) return;
    final draft = ref.read(scoreDraftProvider(widget.candidateId));
    final trimmedFeedback = draft.feedback.trim();
    final item = PendingEvaluation(
      candidateId: widget.candidateId,
      juryName: jury.juryName,
      scores: draft.scores,
      feedback: trimmedFeedback.isEmpty ? null : trimmedFeedback,
    );

    setState(() {
      _submitting = true;
      _message = null;
    });
    final api = ref.read(apiClientProvider);
    try {
      await api.request<Map<String, dynamic>>(
        'POST',
        '/api/evaluations',
        body: item.toJson(),
        decode: (json) => json as Map<String, dynamic>,
      );
      ref.invalidate(candidatesProvider(jury.session.id));
      if (mounted) setState(() => _message = 'Evaluation submitted.');
    } on ApiException catch (error) {
      if (error.isNetwork) {
        ref.read(outboxProvider.notifier).enqueue(item);
        if (mounted) {
          setState(() => _message = 'Offline. Saved and will retry when you reconnect.');
        }
      } else if (mounted) {
        setState(() => _message = error.message);
      }
    } finally {
      if (mounted) setState(() => _submitting = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final jury = ref.watch(juryContextProvider);
    if (jury == null) return const SizedBox.shrink();
    final criteriaAsync = ref.watch(criteriaProvider(jury.session.id));
    final draft = ref.watch(scoreDraftProvider(widget.candidateId));
    final theme = Theme.of(context);

    return Scaffold(
      appBar: AppBar(title: const Text('Score pitch')),
      body: criteriaAsync.when(
        loading: () => const Center(child: CircularProgressIndicator()),
        error: (error, _) => Center(child: Text('Could not load criteria: $error')),
        data: (criteria) {
          final percentage = draft.weightedPercentage(criteria);
          return ListView(
            padding: const EdgeInsets.all(16),
            children: [
              Card(
                child: Padding(
                  padding: const EdgeInsets.all(16),
                  child: Row(
                    children: [
                      Expanded(child: Text('Weighted total', style: theme.textTheme.titleMedium)),
                      Text('${percentage.toStringAsFixed(1)}%', style: theme.textTheme.headlineSmall),
                    ],
                  ),
                ),
              ),
              const SizedBox(height: 12),
              for (final criterion in criteria)
                _CriterionCard(
                  criterion: criterion,
                  value: draft.scores[criterion.id] ?? 0,
                  onChanged: (value) => ref
                      .read(scoreDraftProvider(widget.candidateId).notifier)
                      .setScore(criterion.id, value, criterion.maxPoints),
                ),
              const SizedBox(height: 12),
              TextFormField(
                initialValue: draft.feedback,
                maxLength: AppConstants.maxFeedbackLength,
                maxLines: 4,
                decoration: const InputDecoration(labelText: 'Overall feedback (optional)'),
                onChanged: (value) => ref
                    .read(scoreDraftProvider(widget.candidateId).notifier)
                    .setFeedback(value),
              ),
              const SizedBox(height: 16),
              if (_message != null)
                Padding(
                  padding: const EdgeInsets.only(bottom: 12),
                  child: Text(_message!, style: theme.textTheme.bodyMedium),
                ),
              FilledButton(
                onPressed: _submitting ? null : _submit,
                child: _submitting
                    ? const SizedBox(
                        width: 20,
                        height: 20,
                        child: CircularProgressIndicator(strokeWidth: 2),
                      )
                    : const Text('Submit evaluation'),
              ),
            ],
          );
        },
      ),
    );
  }
}

class _CriterionCard extends StatelessWidget {
  const _CriterionCard({required this.criterion, required this.value, required this.onChanged});

  final Criteria criterion;
  final double value;
  final ValueChanged<double> onChanged;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Card(
      margin: const EdgeInsets.only(bottom: 12),
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Expanded(child: Text(criterion.name, style: theme.textTheme.titleMedium)),
                Text(
                  '${value.toStringAsFixed(value % 1 == 0 ? 0 : 1)} / ${criterion.maxPoints}',
                  style: theme.textTheme.titleMedium,
                ),
              ],
            ),
            if (criterion.description != null)
              Text(criterion.description!, style: theme.textTheme.bodySmall),
            Text('Weight ${criterion.weight}', style: theme.textTheme.labelSmall),
            Slider(
              value: value,
              min: 0,
              max: criterion.maxPoints.toDouble(),
              divisions: criterion.maxPoints > 0 ? criterion.maxPoints : null,
              label: value.toStringAsFixed(0),
              onChanged: onChanged,
            ),
          ],
        ),
      ),
    );
  }
}
