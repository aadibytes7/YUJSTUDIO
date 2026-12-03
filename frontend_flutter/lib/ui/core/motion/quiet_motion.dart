import 'dart:async';
import 'dart:ui';

import 'package:material_ui/material_ui.dart';

import '../../../domain/models/studio_models.dart';
import '../theme/quiet_tokens.dart';

/// Motion tokens modeled directly on LearnLoop's exponential deceleration curves.
abstract final class QuietCurves {
  /// Matches CSS `cubic-bezier(0.16, 1, 0.3, 1)`: rapid launch, silk-smooth tail.
  static const Curve easeOutExpo = Cubic(0.16, 1.0, 0.3, 1.0);
  static const Duration fast = Duration(milliseconds: 220);
  static const Duration medium = Duration(milliseconds: 420);
  static const Duration slow = Duration(milliseconds: 680);
}

/// Momentum-friendly scroll behavior across web mouse, trackpad, and touch.
class QuietScrollBehavior extends MaterialScrollBehavior {
  const QuietScrollBehavior();

  @override
  Set<PointerDeviceKind> get dragDevices => const {
        PointerDeviceKind.touch,
        PointerDeviceKind.mouse,
        PointerDeviceKind.trackpad,
        PointerDeviceKind.stylus,
      };

  @override
  ScrollPhysics getScrollPhysics(BuildContext context) {
    return const BouncingScrollPhysics(
      decelerationRate: ScrollDecelerationRate.fast,
      parent: AlwaysScrollableScrollPhysics(),
    );
  }
}

/// Staggered scroll/mount reveal matching `.qs-scroll-reveal` behavior.
class QuietScrollReveal extends StatefulWidget {
  const QuietScrollReveal({
    super.key,
    required this.child,
    this.delay = Duration.zero,
    this.offsetY = 18,
  });

  final Widget child;
  final Duration delay;
  final double offsetY;

  @override
  State<QuietScrollReveal> createState() => _QuietScrollRevealState();
}

class _QuietScrollRevealState extends State<QuietScrollReveal>
    with SingleTickerProviderStateMixin {
  late final AnimationController _controller;
  late final Animation<double> _opacity;
  late final Animation<Offset> _slide;
  Timer? _timer;

  @override
  void initState() {
    super.initState();
    _controller = AnimationController(
      vsync: this,
      duration: QuietCurves.medium,
    );
    final curved = CurvedAnimation(
      parent: _controller,
      curve: QuietCurves.easeOutExpo,
    );
    _opacity = curved;
    _slide = Tween<Offset>(
      begin: Offset(0, widget.offsetY / 400),
      end: Offset.zero,
    ).animate(curved);

    if (widget.delay == Duration.zero) {
      _controller.forward();
    } else {
      _timer = Timer(widget.delay, () {
        if (mounted) _controller.forward();
      });
    }
  }

  @override
  void dispose() {
    _timer?.cancel();
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    if (MediaQuery.disableAnimationsOf(context)) {
      return widget.child;
    }
    return FadeTransition(
      opacity: _opacity,
      child: SlideTransition(
        position: _slide,
        child: widget.child,
      ),
    );
  }
}

/// Ambient pulsing status indicator (`.pulse-dot` from LearnLoop).
class QuietPulseDot extends StatefulWidget {
  const QuietPulseDot({
    super.key,
    required this.color,
    this.size = 8,
  });

  final Color color;
  final double size;

  @override
  State<QuietPulseDot> createState() => _QuietPulseDotState();
}

class _QuietPulseDotState extends State<QuietPulseDot>
    with SingleTickerProviderStateMixin {
  late final AnimationController _controller;

  @override
  void initState() {
    super.initState();
    _controller = AnimationController(
      vsync: this,
      duration: const Duration(milliseconds: 1900),
    )..repeat();
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    if (MediaQuery.disableAnimationsOf(context)) {
      return Container(
        width: widget.size,
        height: widget.size,
        decoration: BoxDecoration(color: widget.color, shape: BoxShape.circle),
      );
    }
    return SizedBox(
      width: widget.size * 2.2,
      height: widget.size * 2.2,
      child: AnimatedBuilder(
        animation: _controller,
        builder: (context, _) {
          final t = _controller.value;
          final haloScale = 1.0 + (t * 1.4);
          final haloAlpha = (1.0 - t).clamp(0.0, 1.0) * 0.45;
          return Stack(
            alignment: Alignment.center,
            children: [
              Transform.scale(
                scale: haloScale,
                child: Container(
                  width: widget.size,
                  height: widget.size,
                  decoration: BoxDecoration(
                    shape: BoxShape.circle,
                    color: widget.color.withValues(alpha: haloAlpha),
                  ),
                ),
              ),
              Container(
                width: widget.size,
                height: widget.size,
                decoration: BoxDecoration(
                  shape: BoxShape.circle,
                  color: widget.color,
                ),
              ),
            ],
          );
        },
      ),
    );
  }
}

/// Smooth exponential hover & press card surface (`400ms`, `Cubic(0.16, 1, 0.3, 1)`).
class QuietHoverSurface extends StatefulWidget {
  const QuietHoverSurface({
    super.key,
    required this.child,
    this.onTap,
    this.backgroundColor,
    this.borderColor,
    this.hoverBorderColor,
    this.borderRadius = 16,
    this.padding = const EdgeInsets.all(20),
    this.semanticLabel,
  });

  final Widget child;
  final VoidCallback? onTap;
  final Color? backgroundColor;
  final Color? borderColor;
  final Color? hoverBorderColor;
  final double borderRadius;
  final EdgeInsetsGeometry padding;
  final String? semanticLabel;

  @override
  State<QuietHoverSurface> createState() => _QuietHoverSurfaceState();
}

class _QuietHoverSurfaceState extends State<QuietHoverSurface> {
  bool _hovered = false;
  bool _pressed = false;

  @override
  Widget build(BuildContext context) {
    final qt = QuietTheme.of(context);
    final reduced = MediaQuery.disableAnimationsOf(context);
    final bg = widget.backgroundColor ?? qt.surface;
    final baseBorder = widget.borderColor ?? qt.line;
    final activeBorder = widget.hoverBorderColor ?? qt.accentOrange.withValues(alpha: 0.65);

    final scale = reduced
        ? 1.0
        : _pressed
            ? 0.985
            : (_hovered && widget.onTap != null)
                ? 1.01
                : 1.0;

    final card = AnimatedContainer(
      duration: reduced ? Duration.zero : QuietCurves.medium,
      curve: QuietCurves.easeOutExpo,
      padding: widget.padding,
      decoration: BoxDecoration(
        color: bg,
        borderRadius: BorderRadius.circular(widget.borderRadius),
        border: Border.all(
          color: _hovered ? activeBorder : baseBorder,
          width: 1,
        ),
        boxShadow: _hovered && qt.isDark
            ? [
                BoxShadow(
                  color: Colors.black.withValues(alpha: 0.32),
                  blurRadius: 24,
                  offset: const Offset(0, 12),
                ),
              ]
            : null,
      ),
      child: widget.child,
    );

    final animated = AnimatedScale(
      scale: scale,
      duration: reduced ? Duration.zero : QuietCurves.medium,
      curve: QuietCurves.easeOutExpo,
      child: card,
    );

    if (widget.onTap == null) {
      return MouseRegion(
        onEnter: (_) => setState(() => _hovered = true),
        onExit: (_) => setState(() => _hovered = false),
        child: animated,
      );
    }

    return Semantics(
      button: true,
      label: widget.semanticLabel,
      child: MouseRegion(
        cursor: SystemMouseCursors.click,
        onEnter: (_) => setState(() => _hovered = true),
        onExit: (_) => setState(() {
          _hovered = false;
          _pressed = false;
        }),
        child: GestureDetector(
          onTapDown: (_) => setState(() => _pressed = true),
          onTapCancel: () => setState(() => _pressed = false),
          onTapUp: (_) => setState(() => _pressed = false),
          onTap: widget.onTap,
          child: FocusableActionDetector(
            actions: <Type, Action<Intent>>{
              ActivateIntent: CallbackAction<ActivateIntent>(
                onInvoke: (_) {
                  widget.onTap?.call();
                  return null;
                },
              ),
            },
            child: animated,
          ),
        ),
      ),
    );
  }
}

/// Smooth tabular integer counter animation (`easeOutExpo`).
class QuietAnimatedCounter extends StatelessWidget {
  const QuietAnimatedCounter({
    super.key,
    required this.value,
    required this.style,
  });

  final int value;
  final TextStyle style;

  @override
  Widget build(BuildContext context) {
    if (MediaQuery.disableAnimationsOf(context)) {
      return Text('$value', style: style);
    }
    return TweenAnimationBuilder<double>(
      tween: Tween<double>(begin: 0, end: value.toDouble()),
      duration: QuietCurves.slow,
      curve: QuietCurves.easeOutExpo,
      builder: (context, current, _) {
        return Text('${current.round()}', style: style);
      },
    );
  }
}

/// Bottom-right Sonner-style editorial toast stack inspired by LearnLoop.
class QuietToastHost extends StatelessWidget {
  const QuietToastHost({
    super.key,
    required this.toasts,
    required this.onDismiss,
  });

  final List<ToastMessage> toasts;
  final ValueChanged<String> onDismiss;

  @override
  Widget build(BuildContext context) {
    if (toasts.isEmpty) return const SizedBox.shrink();
    final qt = QuietTheme.of(context);
    return Positioned(
      right: 24,
      bottom: 96,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.end,
        mainAxisSize: MainAxisSize.min,
        children: [
          for (final toast in toasts.take(3))
            Padding(
              padding: const EdgeInsets.only(top: 8),
              child: QuietScrollReveal(
                key: ValueKey(toast.id),
                offsetY: 16,
                child: ClipRRect(
                  borderRadius: BorderRadius.circular(12),
                  child: BackdropFilter(
                    filter: ImageFilter.blur(sigmaX: 12, sigmaY: 12),
                    child: Container(
                      constraints: const BoxConstraints(maxWidth: 340),
                      padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
                      decoration: BoxDecoration(
                        color: qt.isDark ? qt.paperCream : const Color(0xFF141414),
                        borderRadius: BorderRadius.circular(12),
                        border: Border.all(
                          color: toast.isWarning
                              ? qt.accentAmber
                              : qt.accentOrange.withValues(alpha: 0.45),
                        ),
                        boxShadow: [
                          BoxShadow(
                            color: Colors.black.withValues(alpha: 0.28),
                            blurRadius: 20,
                            offset: const Offset(0, 10),
                          ),
                        ],
                      ),
                      child: Row(
                        mainAxisSize: MainAxisSize.min,
                        children: [
                          Container(
                            width: 8,
                            height: 8,
                            decoration: BoxDecoration(
                              shape: BoxShape.circle,
                              color: toast.isWarning ? qt.accentAmber : qt.accentOrange,
                            ),
                          ),
                          const SizedBox(width: 10),
                          Flexible(
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              mainAxisSize: MainAxisSize.min,
                              children: [
                                Text(
                                  toast.title,
                                  style: qt.bodyStyle.copyWith(
                                    color: qt.isDark ? qt.paperInk : const Color(0xFFF6F5F1),
                                    fontWeight: FontWeight.w600,
                                    fontSize: 13,
                                  ),
                                ),
                                if (toast.subtitle != null) ...[
                                  const SizedBox(height: 2),
                                  Text(
                                    toast.subtitle!,
                                    style: qt.monoStyle.copyWith(
                                      color: qt.isDark
                                          ? qt.paperSubtle
                                          : const Color(0xFFA0A0A8),
                                      fontSize: 11,
                                    ),
                                  ),
                                ],
                              ],
                            ),
                          ),
                          const SizedBox(width: 8),
                          IconButton(
                            visualDensity: VisualDensity.compact,
                            onPressed: () => onDismiss(toast.id),
                            icon: Icon(
                              Icons.close_rounded,
                              size: 16,
                              color: qt.isDark ? qt.paperSubtle : const Color(0xFFA0A0A8),
                            ),
                          ),
                        ],
                      ),
                    ),
                  ),
                ),
              ),
            ),
        ],
      ),
    );
  }
}
