import 'package:dio/dio.dart';

import 'constants.dart';

class ApiException implements Exception {
  ApiException(this.message, {this.statusCode, this.isNetwork = false});

  final String message;
  final int? statusCode;
  final bool isNetwork;

  @override
  String toString() => message;
}

/// Enveloppe légère autour de Dio qui convertit les erreurs de transport et HTTP en ApiException.
class ApiClient {
  ApiClient({Dio? dio, String? baseUrl})
      : _dio = dio ??
            Dio(
              BaseOptions(
                baseUrl: baseUrl ?? ApiConstants.baseUrl,
                connectTimeout: ApiConstants.connectTimeout,
                receiveTimeout: ApiConstants.receiveTimeout,
                headers: {'Content-Type': 'application/json'},
              ),
            );

  final Dio _dio;

  Future<T> request<T>(
    String method,
    String path, {
    Object? body,
    required T Function(dynamic json) decode,
  }) async {
    try {
      final response = await _dio.request<dynamic>(
        path,
        data: body,
        options: Options(method: method),
      );
      return decode(response.data);
    } on DioException catch (error) {
      throw _translate(error);
    }
  }

  ApiException _translate(DioException error) {
    final response = error.response;
    if (response != null) {
      final data = response.data;
      final detail = data is Map ? data['detail'] : null;
      final message = detail is String ? detail : 'La requête a échoué (${response.statusCode})';
      return ApiException(message, statusCode: response.statusCode);
    }
    return ApiException(
      'Impossible de joindre le serveur. Vérifiez votre connexion et réessayez.',
      isNetwork: true,
    );
  }
}
