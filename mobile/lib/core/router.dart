import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../providers/session_provider.dart';
import '../screens/candidates_screen.dart';
import '../screens/dashboard_screen.dart';
import '../screens/evaluation_screen.dart';
import '../screens/join_screen.dart';

final routerProvider = Provider<GoRouter>((ref) {
  final jury = ref.watch(juryContextProvider);

  return GoRouter(
    initialLocation: '/join',
    redirect: (context, state) {
      final joined = jury != null;
      final onJoin = state.matchedLocation == '/join';
      if (!joined && !onJoin) return '/join';
      if (joined && onJoin) return '/dashboard';
      return null;
    },
    routes: [
      GoRoute(path: '/join', builder: (context, state) => const JoinScreen()),
      GoRoute(path: '/dashboard', builder: (context, state) => const DashboardScreen()),
      GoRoute(path: '/candidates', builder: (context, state) => const CandidatesScreen()),
      GoRoute(
        path: '/evaluate/:candidateId',
        builder: (context, state) => EvaluationScreen(
          candidateId: int.parse(state.pathParameters['candidateId']!),
        ),
      ),
    ],
  );
});
