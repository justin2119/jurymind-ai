import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'constants.dart';

const String serverUrlPrefsKey = 'server_base_url';

/// Returns the normalized server base URL (scheme, host and optional port only),
/// or null when the input is not a valid http or https address with a host.
String? normalizeServerUrl(String raw) {
  var value = raw.trim();
  if (value.isEmpty) return null;
  if (!value.contains('://')) value = 'http://$value';
  final uri = Uri.tryParse(value);
  if (uri == null || (uri.scheme != 'http' && uri.scheme != 'https') || uri.host.isEmpty) {
    return null;
  }
  final port = uri.hasPort ? ':${uri.port}' : '';
  return '${uri.scheme}://${uri.host}$port';
}

/// Holds the server base URL used by the REST client and the WebSocket.
/// Starts at the build-time default and is replaced by the saved value once loaded.
class ServerUrlNotifier extends StateNotifier<String> {
  ServerUrlNotifier() : super(ApiConstants.baseUrl) {
    _load();
  }

  bool _userChanged = false;

  Future<void> _load() async {
    final prefs = await SharedPreferences.getInstance();
    final saved = prefs.getString(serverUrlPrefsKey);
    if (!mounted || _userChanged || saved == null) return;
    final normalized = normalizeServerUrl(saved);
    if (normalized != null) state = normalized;
  }

  /// Saves a new server address. Returns false and changes nothing when the address is invalid.
  Future<bool> save(String raw) async {
    final normalized = normalizeServerUrl(raw);
    if (normalized == null) return false;
    _userChanged = true;
    state = normalized;
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString(serverUrlPrefsKey, normalized);
    return true;
  }

  /// Restores the build-time default address and forgets the saved one.
  Future<void> reset() async {
    _userChanged = true;
    state = ApiConstants.baseUrl;
    final prefs = await SharedPreferences.getInstance();
    await prefs.remove(serverUrlPrefsKey);
  }
}

final serverUrlProvider = StateNotifierProvider<ServerUrlNotifier, String>(
  (ref) => ServerUrlNotifier(),
);
