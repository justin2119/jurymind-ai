import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../core/constants.dart';
import '../core/network.dart';
import '../core/theme.dart';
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
  final _feedbackController = TextEditingController();
  bool _submitting = false;
  bool _prefilled = false;
  int? _existingId;
  String? _message;

  @override
  void initState() {
    super.initState();
    // Charge une évaluation déjà soumise par ce juré, afin de la modifier au lieu d'en créer un doublon.
    WidgetsBinding.instance.addPostFrameCallback((_) async {
      try {
        final existing = await ref.read(existingEvaluationProvider(widget.candidateId).future);
        if (mounted && existing != null) _applyExisting(existing);
      } catch (_) {
        // Laisse le formulaire vide si la recherche échoue. L'envoi créera une nouvelle évaluation.
      }
    });
  }

  @override
  void dispose() {
    _feedbackController.dispose();
    super.dispose();
  }

  void _applyExisting(Evaluation evaluation) {
    if (_prefilled) return;
    _prefilled = true;
    final feedback = evaluation.feedback ?? '';
    ref.read(scoreDraftProvider(widget.candidateId).notifier).load(evaluation.scores, feedback);
    _feedbackController.text = feedback;
    setState(() {
      _existingId = evaluation.id;
      _message = 'Modification de votre évaluation enregistrée.';
    });
  }

  Future<void> _submit() async {
    final jury = ref.read(juryContextProvider);
    if (jury == null) return;
    final draft = ref.read(scoreDraftProvider(widget.candidateId));
    final trimmedFeedback = draft.feedback.trim();
    final feedback = trimmedFeedback.isEmpty ? null : trimmedFeedback;
    final item = PendingEvaluation(
      candidateId: widget.candidateId,
      juryName: jury.juryName,
      scores: draft.scores,
      feedback: feedback,
    );

    setState(() {
      _submitting = true;
      _message = null;
    });
    final api = ref.read(apiClientProvider);
    try {
      if (_existingId != null) {
        final updated = await api.request<Evaluation>(
          'PATCH',
          '/api/evaluations/$_existingId',
          body: {
            'scores': draft.scores.map((key, value) => MapEntry(key.toString(), value)),
            'feedback': feedback,
          },
          decode: (json) => Evaluation.fromJson(json as Map<String, dynamic>),
        );
        if (mounted) setState(() => _message = 'Évaluation mise à jour.');
        _existingId = updated.id;
      } else {
        final created = await api.request<Evaluation>(
          'POST',
          '/api/evaluations',
          body: item.toJson(),
          decode: (json) => Evaluation.fromJson(json as Map<String, dynamic>),
        );
        _existingId = created.id;
        if (mounted) setState(() => _message = 'Évaluation envoyée.');
      }
      ref.invalidate(candidatesProvider(jury.session.id));
    } on ApiException catch (error) {
      if (!mounted) return;
      if (error.isNetwork && _existingId == null) {
        // Seules les nouvelles soumissions peuvent être mises en file d'attente. Les modifications exigent que le serveur soit joignable.
        ref.read(outboxProvider.notifier).enqueue(item);
        setState(() => _message = 'Hors ligne. Enregistré et renvoyé à la reconnexion.');
      } else {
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
      appBar: AppBar(title: Text(_existingId == null ? 'Évaluer la présentation' : 'Modifier l\'évaluation')),
      body: criteriaAsync.when(
        loading: () => const Center(child: CircularProgressIndicator()),
        error: (error, _) => Center(child: Text('Impossible de charger les critères : $error')),
        data: (criteria) {
          final percentage = draft.weightedPercentage(criteria);
          final fraction = (percentage / 100).clamp(0.0, 1.0).toDouble();
          final scoreColor = percentage >= 75
              ? AppTheme.success
              : percentage >= 40
                  ? AppTheme.primary
                  : AppTheme.coral;
          return ListView(
            padding: const EdgeInsets.all(16),
            children: [
              Card(
                child: Padding(
                  padding: const EdgeInsets.all(16),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Row(
                        children: [
                          Expanded(child: Text('Total pondéré', style: theme.textTheme.titleMedium)),
                          Text(
                            '${percentage.toStringAsFixed(1)}%',
                            style: theme.textTheme.headlineSmall?.copyWith(color: scoreColor),
                          ),
                        ],
                      ),
                      const SizedBox(height: 12),
                      ClipRRect(
                        borderRadius: BorderRadius.circular(999),
                        child: LinearProgressIndicator(
                          value: fraction,
                          minHeight: 8,
                          color: scoreColor,
                          backgroundColor: AppTheme.surfaceRaised,
                        ),
                      ),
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
                controller: _feedbackController,
                maxLength: AppConstants.maxFeedbackLength,
                maxLines: 4,
                decoration: const InputDecoration(labelText: 'Commentaire général (facultatif)'),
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
                        child: CircularProgressIndicator(strokeWidth: 2, color: AppTheme.background),
                      )
                    : Text(_existingId == null ? "Envoyer l'évaluation" : 'Enregistrer'),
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
                  style: theme.textTheme.titleMedium?.copyWith(color: AppTheme.primary),
                ),
              ],
            ),
            if (criterion.description != null)
              Text(criterion.description!, style: theme.textTheme.bodySmall),
            Text('Pondération ${criterion.weight}', style: theme.textTheme.labelSmall),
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
