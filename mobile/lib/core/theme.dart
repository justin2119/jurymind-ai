import 'package:flutter/material.dart';

class AppTheme {
  AppTheme._();

  static const double cardRadius = 16;

  // Backgrounds
  static const Color background = Color(0xFF0B1120);
  static const Color backgroundAlt = Color(0xFF0F172A);

  // Surfaces and borders
  static const Color surface = Color(0xFF1E293B);
  static const Color surfaceRaised = Color(0xFF334155);
  static const Color border = Color(0xFF334155);
  static const Color borderStrong = Color(0xFF475569);

  // Accents
  static const Color primary = Color(0xFF06B6D4);
  static const Color teal = Color(0xFF14B8A6);
  static const Color success = Color(0xFF22C55E);
  static const Color lime = Color(0xFF84CC16);
  static const Color amber = Color(0xFFF59E0B);
  static const Color coral = Color(0xFFF43F5E);

  // Text
  static const Color textPrimary = Color(0xFFFFFFFF);
  static const Color textSecondary = Color(0xFF94A3B8);
  static const Color textTertiary = Color(0xFFCBD5E1);

  static ThemeData light() => _build(Brightness.light);
  static ThemeData dark() => _build(Brightness.dark);

  static ThemeData _build(Brightness brightness) {
    final isDark = brightness == Brightness.dark;
    final scaffold = isDark ? background : const Color(0xFFF1F5F9);
    final surfaceColor = isDark ? surface : Colors.white;
    final borderColor = isDark ? border : const Color(0xFFE2E8F0);
    final scheme = ColorScheme.fromSeed(
      seedColor: primary,
      brightness: brightness,
    ).copyWith(
      primary: primary,
      onPrimary: background,
      secondary: teal,
      tertiary: success,
      error: coral,
      surface: surfaceColor,
      onSurface: isDark ? textPrimary : const Color(0xFF0F172A),
      outline: isDark ? borderStrong : const Color(0xFFCBD5E1),
      outlineVariant: borderColor,
    );
    final base = ThemeData(brightness: brightness).textTheme;
    final textTheme = base
        .apply(
          bodyColor: isDark ? textTertiary : const Color(0xFF334155),
          displayColor: isDark ? textPrimary : const Color(0xFF0F172A),
        )
        .copyWith(
          headlineSmall: base.headlineSmall?.copyWith(
            fontWeight: FontWeight.w700,
            color: isDark ? textPrimary : const Color(0xFF0F172A),
          ),
          titleMedium: base.titleMedium?.copyWith(
            fontWeight: FontWeight.w600,
            color: isDark ? textPrimary : const Color(0xFF0F172A),
          ),
          labelMedium: base.labelMedium?.copyWith(
            letterSpacing: 0.8,
            color: isDark ? textSecondary : const Color(0xFF64748B),
          ),
        );
    return ThemeData(
      useMaterial3: true,
      brightness: brightness,
      colorScheme: scheme,
      scaffoldBackgroundColor: scaffold,
      textTheme: textTheme,
      appBarTheme: AppBarTheme(
        backgroundColor: scaffold,
        foregroundColor: isDark ? textPrimary : const Color(0xFF0F172A),
        elevation: 0,
        scrolledUnderElevation: 0,
        surfaceTintColor: Colors.transparent,
        centerTitle: false,
      ),
      cardTheme: CardThemeData(
        elevation: 0,
        color: surfaceColor,
        surfaceTintColor: Colors.transparent,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(cardRadius),
          side: BorderSide(color: borderColor),
        ),
      ),
      inputDecorationTheme: InputDecorationTheme(
        filled: true,
        fillColor: isDark ? backgroundAlt : Colors.white,
        border: OutlineInputBorder(
          borderRadius: BorderRadius.circular(12),
          borderSide: BorderSide(color: borderColor),
        ),
        enabledBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(12),
          borderSide: BorderSide(color: borderColor),
        ),
        focusedBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(12),
          borderSide: const BorderSide(color: primary, width: 2),
        ),
      ),
      filledButtonTheme: FilledButtonThemeData(
        style: FilledButton.styleFrom(
          backgroundColor: primary,
          foregroundColor: background,
          minimumSize: const Size.fromHeight(52),
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
          textStyle: const TextStyle(fontWeight: FontWeight.w600),
        ),
      ),
      sliderTheme: SliderThemeData(
        activeTrackColor: primary,
        inactiveTrackColor: borderColor,
        thumbColor: primary,
        overlayColor: primary.withValues(alpha: 0.15),
        valueIndicatorColor: primary,
        valueIndicatorTextStyle: const TextStyle(color: background, fontWeight: FontWeight.w700),
      ),
      dividerTheme: DividerThemeData(color: borderColor),
      progressIndicatorTheme: const ProgressIndicatorThemeData(color: primary),
    );
  }

  static Color statusColor(String status) {
    switch (status) {
      case 'pitching':
        return amber;
      case 'evaluated':
        return success;
      default:
        return textSecondary;
    }
  }
}
