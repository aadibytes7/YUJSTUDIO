import 'package:material_ui/material_ui.dart';

/// LearnLoop-inspired high-contrast editorial tokens for YUJ Studio.
@immutable
class QuietTheme extends ThemeExtension<QuietTheme> {
  const QuietTheme({
    required this.isDark,
    required this.canvas,
    required this.signalBlack,
    required this.surface,
    required this.surfaceElevated,
    required this.paperCream,
    required this.paperInk,
    required this.paperSubtle,
    required this.ink,
    required this.inkMuted,
    required this.inkDim,
    required this.line,
    required this.accentOrange,
    required this.accentCyan,
    required this.accentMint,
    required this.accentViolet,
    required this.accentAmber,
    required this.dockGlass,
  });

  final bool isDark;
  final Color canvas;
  final Color signalBlack;
  final Color surface;
  final Color surfaceElevated;
  final Color paperCream;
  final Color paperInk;
  final Color paperSubtle;
  final Color ink;
  final Color inkMuted;
  final Color inkDim;
  final Color line;
  final Color accentOrange;
  final Color accentCyan;
  final Color accentMint;
  final Color accentViolet;
  final Color accentAmber;
  final Color dockGlass;

  static const dark = QuietTheme(
    isDark: true,
    canvas: Color(0xFF141414),
    signalBlack: Color(0xFF000000),
    surface: Color(0xFF1B1B1E),
    surfaceElevated: Color(0xFF222226),
    paperCream: Color(0xFFF4F1EA),
    paperInk: Color(0xFF141414),
    paperSubtle: Color(0xFF5A574F),
    ink: Color(0xFFF6F5F1),
    inkMuted: Color(0xFFA0A0A8),
    inkDim: Color(0xFF72727A),
    line: Color(0xFF2B2B30),
    accentOrange: Color(0xFFFF5500),
    accentCyan: Color(0xFF00E5C0),
    accentMint: Color(0xFF35D69A),
    accentViolet: Color(0xFFA78BFA),
    accentAmber: Color(0xFFF7C25C),
    dockGlass: Color(0xDF18181B),
  );

  static const light = QuietTheme(
    isDark: false,
    canvas: Color(0xFFF4F1EA),
    signalBlack: Color(0xFF141414),
    surface: Color(0xFFFFFFFF),
    surfaceElevated: Color(0xFFFAF8F3),
    paperCream: Color(0xFF141414),
    paperInk: Color(0xFFF6F5F1),
    paperSubtle: Color(0xFFA0A0A8),
    ink: Color(0xFF141414),
    inkMuted: Color(0xFF5B5852),
    inkDim: Color(0xFF7D7970),
    line: Color(0xFFE0DBD0),
    accentOrange: Color(0xFFFF5500),
    accentCyan: Color(0xFF009B82),
    accentMint: Color(0xFF1C9E6E),
    accentViolet: Color(0xFF7252D3),
    accentAmber: Color(0xFFC47F17),
    dockGlass: Color(0xE8161618),
  );

  static QuietTheme of(BuildContext context) {
    return Theme.of(context).extension<QuietTheme>() ?? dark;
  }

  TextStyle get displayStyle => TextStyle(
        fontFamily: 'Space Grotesk',
        fontFamilyFallback: const ['Inter', 'Segoe UI', 'sans-serif'],
        fontWeight: FontWeight.w700,
        letterSpacing: -1.8,
        height: 0.92,
        color: ink,
      );

  TextStyle get headingStyle => TextStyle(
        fontFamily: 'Space Grotesk',
        fontFamilyFallback: const ['Inter', 'Segoe UI', 'sans-serif'],
        fontWeight: FontWeight.w600,
        letterSpacing: -0.4,
        color: ink,
      );

  TextStyle get monoStyle => TextStyle(
        fontFamily: 'DM Mono',
        fontFamilyFallback: const ['JetBrains Mono', 'Consolas', 'monospace'],
        fontWeight: FontWeight.w500,
        letterSpacing: 0.9,
        color: inkMuted,
      );

  TextStyle get bodyStyle => TextStyle(
        fontFamily: 'DM Sans',
        fontFamilyFallback: const ['Inter', 'Segoe UI', 'sans-serif'],
        fontWeight: FontWeight.w400,
        height: 1.5,
        color: inkMuted,
      );

  @override
  QuietTheme copyWith({
    bool? isDark,
    Color? canvas,
    Color? signalBlack,
    Color? surface,
    Color? surfaceElevated,
    Color? paperCream,
    Color? paperInk,
    Color? paperSubtle,
    Color? ink,
    Color? inkMuted,
    Color? inkDim,
    Color? line,
    Color? accentOrange,
    Color? accentCyan,
    Color? accentMint,
    Color? accentViolet,
    Color? accentAmber,
    Color? dockGlass,
  }) {
    return QuietTheme(
      isDark: isDark ?? this.isDark,
      canvas: canvas ?? this.canvas,
      signalBlack: signalBlack ?? this.signalBlack,
      surface: surface ?? this.surface,
      surfaceElevated: surfaceElevated ?? this.surfaceElevated,
      paperCream: paperCream ?? this.paperCream,
      paperInk: paperInk ?? this.paperInk,
      paperSubtle: paperSubtle ?? this.paperSubtle,
      ink: ink ?? this.ink,
      inkMuted: inkMuted ?? this.inkMuted,
      inkDim: inkDim ?? this.inkDim,
      line: line ?? this.line,
      accentOrange: accentOrange ?? this.accentOrange,
      accentCyan: accentCyan ?? this.accentCyan,
      accentMint: accentMint ?? this.accentMint,
      accentViolet: accentViolet ?? this.accentViolet,
      accentAmber: accentAmber ?? this.accentAmber,
      dockGlass: dockGlass ?? this.dockGlass,
    );
  }

  @override
  QuietTheme lerp(ThemeExtension<QuietTheme>? other, double t) {
    if (other is! QuietTheme) return this;
    return QuietTheme(
      isDark: t < 0.5 ? isDark : other.isDark,
      canvas: Color.lerp(canvas, other.canvas, t)!,
      signalBlack: Color.lerp(signalBlack, other.signalBlack, t)!,
      surface: Color.lerp(surface, other.surface, t)!,
      surfaceElevated: Color.lerp(surfaceElevated, other.surfaceElevated, t)!,
      paperCream: Color.lerp(paperCream, other.paperCream, t)!,
      paperInk: Color.lerp(paperInk, other.paperInk, t)!,
      paperSubtle: Color.lerp(paperSubtle, other.paperSubtle, t)!,
      ink: Color.lerp(ink, other.ink, t)!,
      inkMuted: Color.lerp(inkMuted, other.inkMuted, t)!,
      inkDim: Color.lerp(inkDim, other.inkDim, t)!,
      line: Color.lerp(line, other.line, t)!,
      accentOrange: Color.lerp(accentOrange, other.accentOrange, t)!,
      accentCyan: Color.lerp(accentCyan, other.accentCyan, t)!,
      accentMint: Color.lerp(accentMint, other.accentMint, t)!,
      accentViolet: Color.lerp(accentViolet, other.accentViolet, t)!,
      accentAmber: Color.lerp(accentAmber, other.accentAmber, t)!,
      dockGlass: Color.lerp(dockGlass, other.dockGlass, t)!,
    );
  }

  static ThemeData buildThemeData(QuietTheme qt) {
    final brightness = qt.isDark ? Brightness.dark : Brightness.light;
    return ThemeData(
      useMaterial3: true,
      brightness: brightness,
      scaffoldBackgroundColor: qt.canvas,
      fontFamily: 'DM Sans',
      fontFamilyFallback: const ['Inter', 'Segoe UI', 'sans-serif'],
      colorScheme: ColorScheme(
        brightness: brightness,
        primary: qt.accentOrange,
        onPrimary: Colors.white,
        secondary: qt.accentCyan,
        onSecondary: const Color(0xFF0E1111),
        error: const Color(0xFFF15B66),
        onError: Colors.white,
        surface: qt.surface,
        onSurface: qt.ink,
      ),
      dividerColor: qt.line,
      extensions: [qt],
    );
  }
}
