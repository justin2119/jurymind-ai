import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../core/theme.dart';
import '../models/candidate.dart';
import '../providers/scoring_provider.dart';
import '../providers/session_provider.dart';
import '../providers/websocket_provider.dart';

class CandidatesScreen extends ConsumerWidget {
  const CandidatesScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final jury = ref.watch(juryContextProvider);
    if (jury == null) return const SizedBox.shrink();
    final sessionId = jury.session.id;
    final candidates = ref.watch(candidatesProvider(sessionId));
    final live = ref.watch(liveSessionProvider(sessionId));
    final outbox = ref.watch(outboxProvider);

    return Scaffold(
      appBar: AppBar(
        title: const Text("File de présentation"),
        actions: [
          if (outbox.isNotEmpty)
            TextButton.icon(
              onPressed: () async {
                final sent = await ref.read(outboxProvider.notifier).flush();
                if (context.mounted) {
                  ScaffoldMessenger.of(context).showSnackBar(
                    SnackBar(content: Text('$sent évaluation(s) en attente envoyée(s).')),
                  );
                }
              },
              icon: const Icon(Icons.sync),
              label: Text('Réessayer ${outbox.length}'),
            ),
        ],
      ),
      body: candidates.when(
        loading: () => const Center(child: CircularProgressIndicator()),
        error: (error, _) => Center(child: Text('Impossible de charger les candidats : $error')),
        data: (list) {
          if (list.isEmpty) {
            return const Center(child: Text("Aucun candidat dans cette session pour l'instant."));
          }
          return RefreshIndicator(
            onRefresh: () async => ref.refresh(candidatesProvider(sessionId).future),
            child: ListView.builder(
              padding: const EdgeInsets.all(16),
              itemCount: list.length,
              itemBuilder: (context, index) {
                final candidate = list[index];
                final isLive = candidate.id == live.activeCandidateId;
                return _CandidateTile(
                  candidate: candidate,
                  isLive: isLive,
                  onTap: () => context.push('/evaluate/${candidate.id}'),
                );
              },
            ),
          );
        },
      ),
    );
  }
}

String _statusLabel(String status) {
  switch (status) {
    case 'pending':
      return 'En attente';
    case 'pitching':
      return 'En cours';
    case 'evaluated':
      return 'Terminé';
    default:
      return status;
  }
}

class _CandidateTile extends StatelessWidget {
  const _CandidateTile({required this.candidate, required this.isLive, required this.onTap});

  final Candidate candidate;
  final bool isLive;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final label = isLive ? 'pitching' : candidate.status;
    final color = AppTheme.statusColor(label);
    return Card(
      margin: const EdgeInsets.only(bottom: 12),
      child: ListTile(
        contentPadding: const EdgeInsets.all(16),
        onTap: onTap,
        leading: CircleAvatar(
          backgroundColor: color.withValues(alpha: 0.15),
          child: Text(
            '${candidate.pitchOrder}',
            style: TextStyle(color: color, fontWeight: FontWeight.w700),
          ),
        ),
        title: Text(candidate.name, style: theme.textTheme.titleMedium),
        subtitle: Text(candidate.projectName, style: theme.textTheme.bodySmall),
        trailing: Container(
          padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
          decoration: BoxDecoration(
            color: color.withValues(alpha: 0.12),
            borderRadius: BorderRadius.circular(999),
            border: Border.all(color: color.withValues(alpha: 0.6)),
          ),
          child: Text(
            _statusLabel(label),
            style: theme.textTheme.labelMedium?.copyWith(color: color, letterSpacing: 0.2),
          ),
        ),
      ),
    );
  }
}
