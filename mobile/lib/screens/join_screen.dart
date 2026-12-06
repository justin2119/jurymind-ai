import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../core/constants.dart';
import '../core/network.dart';
import '../core/qr_payload.dart';
import '../core/server_config.dart';
import '../core/theme.dart';
import '../providers/session_provider.dart';
import 'qr_scan_screen.dart';
import 'server_settings_dialog.dart';

class JoinScreen extends ConsumerStatefulWidget {
  const JoinScreen({super.key});

  @override
  ConsumerState<JoinScreen> createState() => _JoinScreenState();
}

class _JoinScreenState extends ConsumerState<JoinScreen> {
  final _formKey = GlobalKey<FormState>();
  final _codeController = TextEditingController();
  final _nameController = TextEditingController();
  bool _loading = false;
  String? _error;

  @override
  void dispose() {
    _codeController.dispose();
    _nameController.dispose();
    super.dispose();
  }

  Future<void> _scanQrCode() async {
    final payload = await Navigator.of(context).push<JoinPayload>(
      MaterialPageRoute(builder: (_) => const QrScanScreen()),
    );
    if (payload == null || !mounted) return;
    setState(() {
      _error = null;
      _codeController.text = payload.code;
    });
    if (payload.serverUrl != null) {
      await ref.read(serverUrlProvider.notifier).save(payload.serverUrl!);
    }
    if (!mounted) return;
    if (_nameController.text.trim().isEmpty) {
      setState(() => _error = 'QR code lu. Saisissez votre nom pour rejoindre la session.');
      return;
    }
    await _join();
  }

  Future<void> _join() async {
    if (!(_formKey.currentState?.validate() ?? false)) return;
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final lookup = ref.read(sessionLookupProvider);
      final session = await lookup(_codeController.text);
      ref.read(juryContextProvider.notifier).join(session, _nameController.text.trim());
    } on ApiException catch (error) {
      if (mounted) setState(() => _error = error.message);
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final serverUrl = ref.watch(serverUrlProvider);
    return Scaffold(
      body: SafeArea(
        child: Center(
          child: SingleChildScrollView(
            padding: const EdgeInsets.all(24),
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 440),
              child: Card(
                child: Padding(
                  padding: const EdgeInsets.all(24),
                  child: Form(
                    key: _formKey,
                    child: Column(
                      mainAxisSize: MainAxisSize.min,
                      crossAxisAlignment: CrossAxisAlignment.stretch,
                      children: [
                        Container(
                          width: 56,
                          height: 56,
                          decoration: BoxDecoration(
                            color: AppTheme.primary.withValues(alpha: 0.12),
                            borderRadius: BorderRadius.circular(16),
                          ),
                          child: const Icon(Icons.gavel, color: AppTheme.primary, size: 28),
                        ),
                        const SizedBox(height: 16),
                        Text('Rejoindre la session', style: theme.textTheme.headlineSmall),
                        const SizedBox(height: 8),
                        Text(
                          "Scannez le QR code affiché sur l'écran du président, ou saisissez le code d'accès.",
                          style: theme.textTheme.bodyMedium,
                        ),
                        const SizedBox(height: 16),
                        FilledButton.icon(
                          onPressed: _loading ? null : () => void _scanQrCode(),
                          icon: const Icon(Icons.qr_code_scanner),
                          label: const Text('Scanner le QR code'),
                        ),
                        const SizedBox(height: 16),
                        TextFormField(
                          controller: _codeController,
                          textCapitalization: TextCapitalization.characters,
                          maxLength: AppConstants.accessCodeLength,
                          decoration: const InputDecoration(labelText: "Code d'accès"),
                          validator: (value) {
                            final trimmed = value?.trim() ?? '';
                            if (trimmed.length != AppConstants.accessCodeLength) {
                              return 'Saisissez le code de ${AppConstants.accessCodeLength} caractères';
                            }
                            return null;
                          },
                        ),
                        const SizedBox(height: 12),
                        TextFormField(
                          controller: _nameController,
                          decoration: const InputDecoration(labelText: 'Nom du juré ou identifiant'),
                          validator: (value) =>
                              (value?.trim().isEmpty ?? true) ? 'Saisissez votre nom' : null,
                        ),
                        if (_error != null) ...[
                          const SizedBox(height: 12),
                          Text(_error!, style: TextStyle(color: theme.colorScheme.error)),
                        ],
                        const SizedBox(height: 24),
                        FilledButton(
                          onPressed: _loading ? null : _join,
                          child: _loading
                              ? const SizedBox(
                                  width: 20,
                                  height: 20,
                                  child: CircularProgressIndicator(strokeWidth: 2, color: AppTheme.background),
                                )
                              : const Text('Rejoindre'),
                        ),
                        const SizedBox(height: 8),
                        TextButton.icon(
                          onPressed: () => showServerSettingsDialog(context),
                          icon: const Icon(Icons.dns_outlined, size: 18),
                          label: Text(
                            'Adresse du serveur : $serverUrl',
                            overflow: TextOverflow.ellipsis,
                          ),
                        ),
                      ],
                    ),
                  ),
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}
