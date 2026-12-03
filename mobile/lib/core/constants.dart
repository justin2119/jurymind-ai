class ApiConstants {
  ApiConstants._();

  /// Default server address. Override at build time: flutter run --dart-define=API_BASE_URL=http://192.168.1.10:8000
  /// It can also be changed at runtime from the join screen (see core/server_config.dart).
  static const String baseUrl = String.fromEnvironment(
    'API_BASE_URL',
    defaultValue: 'http://10.0.2.2:8000',
  );

  static const Duration connectTimeout = Duration(seconds: 8);
  static const Duration receiveTimeout = Duration(seconds: 15);

  static String wsUrlForSession(int sessionId, {String? baseUrl}) {
    final uri = Uri.parse(baseUrl ?? ApiConstants.baseUrl);
    final scheme = uri.scheme == 'https' ? 'wss' : 'ws';
    return uri.replace(scheme: scheme, path: '/ws/session/$sessionId').toString();
  }
}

class AppConstants {
  AppConstants._();

  static const int accessCodeLength = 6;
  static const int maxFeedbackLength = 1000;
}
