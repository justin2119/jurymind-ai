# JuryMind Mobile (Jury Member Client)

Flutter client for jury members. Uses Riverpod for state, go_router for navigation, Dio for REST, and web_socket_channel for live updates.

## Requirements

- Flutter 3.22 or newer (Dart 3.4 or newer)
- The JuryMind backend running (see ../backend/README.md)

## Run

```powershell
flutter pub get
flutter run --dart-define=API_BASE_URL=http://<your-computer-lan-ip>:8000
```

The default base URL is http://10.0.2.2:8000, which reaches the host machine from the Android emulator. On a physical phone or tablet, pass your computer's LAN IP as shown above.

## Structure

- lib/core: constants, theme, Dio client, WebSocket client with backoff reconnect, router
- lib/models: session, candidate, criteria, evaluation, WebSocket message
- lib/providers: session context, criteria and candidate lookups, live WebSocket state, scoring draft and offline outbox
- lib/screens: join, dashboard, evaluation, candidates

## Known limits

- Joining scans GET /api/sessions for a matching access code. The backend has no access-code lookup endpoint yet.
- The backend has no endpoint to list a jury member's own evaluations, so the Pitch Queue shows candidate status only. Viewing and editing past evaluations needs backend GET and PATCH routes for evaluations, which are not in this PR.
- The pitch timer counts up from the moment a candidate becomes active. The backend does not emit TIMER_TICK.
- Offline submissions are kept in memory and are lost if the app restarts.
- Not run or analyzed in this environment. Run `flutter analyze` before merging.
