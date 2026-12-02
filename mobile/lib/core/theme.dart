import 'package:flutter/material.dart';

class AppTheme {
  AppTheme._();

  static const double cardRadius = 16;
  static const Color _indigo = Color(0xFF4F46E5);
  static const Color _emerald = Color(0xFF10B981);
  static const Color _rose = Color(0xFFF43F5E);

  static ThemeData light() => _build(Brightness.light);
  static ThemeData dark() => _build(Brightness.dark);

  static ThemeData _build(Brightness brightness) {
    final isDark = brightness == Brightness.dark;
    final scheme = ColorScheme.fromSeed(
      seedColor: _indigo,
      brightness: brightness,
      primary: _indigo,
      error: _rose,
    );
    return ThemeData(
      useMaterial3: true,
      colorScheme: scheme,
      scaffoldBackgroundColor: isDark ? const Color(0xFF020617) : const Color(0xFFF1F5F9),
      cardTheme: CardThemeData(
        elevation: 0,
        color: isDark ? const Color(0xFF0F172A) : Colors.white,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(cardRadius),
          side: BorderSide(color: isDark ? const Color(0xFF1E293B) : const Color(0xFFE2E8F0)),
        ),
      ),
      inputDecorationTheme: InputDecorationTheme(
        border: OutlineInputBorder(borderRadius: BorderRadius.circular(12)),
        filled: true,
      ),
      filledButtonTheme: FilledButtonThemeData(
        style: FilledButton.styleFrom(
          minimumSize: const Size.fromHeight(52),
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
        ),
      ),
    );
  }

  static Color statusColor(String status) {
    switch (status) {
      case 'pitching':
        return _indigo;
      case 'evaluated':
        return _emerald;
      default:
        return const Color(0xFF94A3B8);
    }
  }
}
