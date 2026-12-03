import 'dart:math' as math;
import 'dart:ui';

import 'package:material_ui/material_ui.dart';
import 'package:flutter/services.dart';
import 'package:go_router/go_router.dart';

import '../../../domain/models/studio_models.dart';
import '../../features/overview/view_models/studio_view_model.dart';
import '../motion/quiet_motion.dart';
import '../theme/quiet_tokens.dart';

/// Persistent LearnLoop-style floating smoked-glass pill topbar + proximity dock.
class QuietShell extends StatelessWidget {
  const QuietShell({
    super.key,
    required this.viewModel,
    required this.currentLocation,
    required this.child,
  });

  final StudioViewModel viewModel;
  final String currentLocation;
  final Widget child;

  @override
  Widget build(BuildContext context) {
    final qt = QuietTheme.of(context);
    final activeDest = AppDestination.fromPath(currentLocation);

    return CallbackShortcuts(
      bindings: <ShortcutActivator, VoidCallback>{
        const SingleActivator(LogicalKeyboardKey.keyK, control: true): () =>
            _openCommandPalette(context),
        const SingleActivator(LogicalKeyboardKey.keyK, meta: true): () =>
            _openCommandPalette(context),
      },
      child: Focus(
        autofocus: true,
        child: Scaffold(
          backgroundColor: qt.canvas,
          body: SizedBox.expand(
            child: Stack(
              children: [
                // Main scrollable viewport with generous bottom clearance for the floating dock.
                Positioned.fill(
                  child: Column(
                    children: [
                      Expanded(child: child),
                    ],
                  ),
                ),

              // Floating Smoked-Glass Pill Top Navigation
              Positioned(
                top: 14,
                left: 16,
                right: 16,
                child: Center(
                  child: ConstrainedBox(
                    constraints: const BoxConstraints(maxWidth: 1280),
                    child: _FloatingTopPill(
                      viewModel: viewModel,
                      active: activeDest,
                      onOpenPalette: () => _openCommandPalette(context),
                    ),
                  ),
                ),
              ),

              // macOS-Style Proximity Magnifying Floating Dock
              Positioned(
                left: 12,
                right: 12,
                bottom: 16,
                child: Center(
                  child: _ProximityFloatingDock(
                    active: activeDest,
                    draftCount: viewModel.snapshot.content
                        .where((c) => c.status == 'draft')
                        .length,
                    onSelect: (dest) {
                      if (dest != activeDest) {
                        context.go(dest.path);
                      }
                    },
                  ),
                ),
              ),

              // Bottom-right Sonner-style editorial toasts
              ListenableBuilder(
                listenable: viewModel,
                builder: (context, _) => QuietToastHost(
                  toasts: viewModel.toasts,
                  onDismiss: viewModel.dismissToast,
                ),
              ),
              ],
            ),
          ),
        ),
      ),
    );
  }

  void _openCommandPalette(BuildContext context) {
    showDialog<void>(
      context: context,
      barrierColor: Colors.black.withValues(alpha: 0.65),
      builder: (dialogCtx) => _CommandPaletteDialog(
        viewModel: viewModel,
        onNavigate: (dest) {
          Navigator.of(dialogCtx).pop();
          context.go(dest.path);
        },
      ),
    );
  }
}

class _FloatingTopPill extends StatelessWidget {
  const _FloatingTopPill({
    required this.viewModel,
    required this.active,
    required this.onOpenPalette,
  });

  final StudioViewModel viewModel;
  final AppDestination active;
  final VoidCallback onOpenPalette;

  @override
  Widget build(BuildContext context) {
    final qt = QuietTheme.of(context);
    return LayoutBuilder(
      builder: (context, constraints) {
        final compact = constraints.maxWidth < 740;
        return ClipRRect(
          borderRadius: BorderRadius.circular(999),
          child: BackdropFilter(
            filter: ImageFilter.blur(sigmaX: 16, sigmaY: 16),
            child: Container(
              padding: EdgeInsets.symmetric(
                horizontal: compact ? 12 : 18,
                vertical: 9,
              ),
              decoration: BoxDecoration(
                color: qt.dockGlass,
                borderRadius: BorderRadius.circular(999),
                border: Border.all(
                  color: Colors.white.withValues(alpha: 0.12),
                ),
                boxShadow: [
                  BoxShadow(
                    color: Colors.black.withValues(alpha: 0.28),
                    blurRadius: 24,
                    offset: const Offset(0, 10),
                  ),
                ],
              ),
              child: Row(
                children: [
                  // Brand mark with pulsing orange LearnLoop dot
                  Flexible(
                    flex: compact ? 1 : 0,
                    child: InkWell(
                      borderRadius: BorderRadius.circular(999),
                      onTap: () => context.go(AppDestination.overview.path),
                      child: Padding(
                        padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                        child: Row(
                          mainAxisSize: MainAxisSize.min,
                          children: [
                            QuietPulseDot(color: qt.accentOrange, size: 8),
                            const SizedBox(width: 8),
                            Flexible(
                              child: Text(
                                'yuj studio',
                                maxLines: 1,
                                overflow: TextOverflow.ellipsis,
                                style: qt.headingStyle.copyWith(
                                  color: Colors.white,
                                  fontSize: 15,
                                  letterSpacing: -0.4,
                                ),
                              ),
                            ),
                          ],
                        ),
                      ),
                    ),
                  ),
                  if (!compact) ...[
                    const SizedBox(width: 14),
                    // Segmented active page + mode pill
                    Container(
                      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 5),
                      decoration: BoxDecoration(
                        color: Colors.white.withValues(alpha: 0.06),
                        borderRadius: BorderRadius.circular(999),
                        border: Border.all(color: Colors.white.withValues(alpha: 0.08)),
                      ),
                      child: Row(
                        mainAxisSize: MainAxisSize.min,
                        children: [
                          Text(
                            '[ ${active.indexTag} — ${active.shortLabel.toUpperCase()} ]',
                            style: qt.monoStyle.copyWith(
                              color: Colors.white.withValues(alpha: 0.85),
                              fontSize: 11,
                            ),
                          ),
                          const SizedBox(width: 10),
                          Container(
                            padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 2),
                            decoration: BoxDecoration(
                              color: qt.accentOrange,
                              borderRadius: BorderRadius.circular(999),
                            ),
                            child: Text(
                              viewModel.snapshot.mode == StudioMode.live ? 'LIVE' : 'PREVIEW',
                              style: qt.monoStyle.copyWith(
                                color: Colors.white,
                                fontSize: 10,
                                fontWeight: FontWeight.w700,
                              ),
                            ),
                          ),
                        ],
                      ),
                    ),
                  ],
                  const Spacer(),
                  // Command Palette trigger
                  InkWell(
                    borderRadius: BorderRadius.circular(999),
                    onTap: onOpenPalette,
                    child: Container(
                      padding: EdgeInsets.symmetric(
                        horizontal: compact ? 10 : 12,
                        vertical: 6,
                      ),
                      decoration: BoxDecoration(
                        color: Colors.white.withValues(alpha: 0.07),
                        borderRadius: BorderRadius.circular(999),
                        border: Border.all(color: Colors.white.withValues(alpha: 0.1)),
                      ),
                      child: Row(
                        mainAxisSize: MainAxisSize.min,
                        children: [
                          Icon(
                            Icons.search_rounded,
                            size: 15,
                            color: Colors.white.withValues(alpha: 0.8),
                          ),
                          if (!compact) ...[
                            const SizedBox(width: 8),
                            Text(
                              'Jump to module...',
                              style: qt.bodyStyle.copyWith(
                                color: Colors.white.withValues(alpha: 0.7),
                                fontSize: 12,
                              ),
                            ),
                            const SizedBox(width: 10),
                            Text(
                              '⌘K',
                              style: qt.monoStyle.copyWith(
                                color: Colors.white.withValues(alpha: 0.55),
                                fontSize: 10.5,
                              ),
                            ),
                          ],
                        ],
                      ),
                    ),
                  ),
                  const SizedBox(width: 8),
                  // Refresh button
                  IconButton(
                    tooltip: 'Refresh Telemetry',
                    visualDensity: VisualDensity.compact,
                    onPressed: viewModel.refresh,
                    icon: Icon(
                      Icons.refresh_rounded,
                      size: 17,
                      color: Colors.white.withValues(alpha: 0.85),
                    ),
                  ),
                  // Theme toggle
                  IconButton(
                    key: const Key('theme_toggle_btn'),
                    tooltip: 'Toggle Charcoal / Paper Theme',
                    visualDensity: VisualDensity.compact,
                    onPressed: viewModel.toggleTheme,
                    icon: Icon(
                      qt.isDark ? Icons.light_mode_rounded : Icons.dark_mode_rounded,
                      size: 17,
                      color: Colors.white.withValues(alpha: 0.9),
                    ),
                  ),
                ],
              ),
            ),
          ),
        );
      },
    );
  }
}

/// macOS-style proximity magnification dock inspired directly by LearnLoop.
class _ProximityFloatingDock extends StatefulWidget {
  const _ProximityFloatingDock({
    required this.active,
    required this.draftCount,
    required this.onSelect,
  });

  final AppDestination active;
  final int draftCount;
  final ValueChanged<AppDestination> onSelect;

  @override
  State<_ProximityFloatingDock> createState() => _ProximityFloatingDockState();
}

class _ProximityFloatingDockState extends State<_ProximityFloatingDock> {
  static const double _itemExtent = 50.0;
  double? _hoverLocalX;

  double _scaleForIndex(int index) {
    final hx = _hoverLocalX;
    if (hx == null) return 1.0;
    final center = index * _itemExtent + (_itemExtent / 2);
    final distance = (hx - center).abs();
    // Gaussian falloff producing LearnLoop-like spatial wave: 1.44 -> 1.24 -> 1.07 -> 1.0
    return 1.0 + 0.44 * math.exp(-math.pow(distance / 76.0, 2));
  }

  int? get _hoveredIndex {
    final hx = _hoverLocalX;
    if (hx == null) return null;
    final idx = (hx / _itemExtent).floor();
    if (idx < 0 || idx >= AppDestination.values.length) return null;
    return idx;
  }

  @override
  Widget build(BuildContext context) {
    final qt = QuietTheme.of(context);
    final reduced = MediaQuery.disableAnimationsOf(context);
    const destinations = AppDestination.values;
    final hoveredIdx = _hoveredIndex;

    final row = MouseRegion(
      onHover: (event) => setState(() => _hoverLocalX = event.localPosition.dx),
      onExit: (_) => setState(() => _hoverLocalX = null),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          for (var i = 0; i < destinations.length; i++)
            _DockTile(
              destination: destinations[i],
              isActive: destinations[i] == widget.active,
              isHovered: hoveredIdx == i,
              scale: reduced ? 1.0 : _scaleForIndex(i),
              badgeCount: destinations[i] == AppDestination.reviews ? widget.draftCount : 0,
              accent: qt.accentOrange,
              onTap: () => widget.onSelect(destinations[i]),
            ),
        ],
      ),
    );

    return LayoutBuilder(
      builder: (context, constraints) {
        return ConstrainedBox(
          constraints: BoxConstraints(maxWidth: constraints.maxWidth),
          child: ClipRRect(
            borderRadius: BorderRadius.circular(20),
            child: BackdropFilter(
              filter: ImageFilter.blur(sigmaX: 16, sigmaY: 16),
              child: Container(
                padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 8),
                decoration: BoxDecoration(
                  color: qt.dockGlass,
                  borderRadius: BorderRadius.circular(20),
                  border: Border.all(color: Colors.white.withValues(alpha: 0.14)),
                  boxShadow: [
                    BoxShadow(
                      color: Colors.black.withValues(alpha: 0.36),
                      blurRadius: 28,
                      offset: const Offset(0, 12),
                    ),
                  ],
                ),
                child: SingleChildScrollView(
                  scrollDirection: Axis.horizontal,
                  child: row,
                ),
              ),
            ),
          ),
        );
      },
    );
  }
}

class _DockTile extends StatelessWidget {
  const _DockTile({
    required this.destination,
    required this.isActive,
    required this.isHovered,
    required this.scale,
    required this.badgeCount,
    required this.accent,
    required this.onTap,
  });

  final AppDestination destination;
  final bool isActive;
  final bool isHovered;
  final double scale;
  final int badgeCount;
  final Color accent;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final qt = QuietTheme.of(context);
    final reduced = MediaQuery.disableAnimationsOf(context);
    return Tooltip(
      message: '${destination.indexTag} · ${destination.label}',
      preferBelow: false,
      verticalOffset: 30,
      decoration: BoxDecoration(
        color: const Color(0xFF0E0E10),
        borderRadius: BorderRadius.circular(8),
        border: Border.all(color: Colors.white.withValues(alpha: 0.14)),
      ),
      textStyle: qt.monoStyle.copyWith(color: Colors.white, fontSize: 11),
      child: SizedBox(
        width: 50,
        height: 46,
        child: InkWell(
          key: Key('dock_${destination.name}'),
          borderRadius: BorderRadius.circular(12),
          onTap: onTap,
          child: AnimatedScale(
            scale: scale,
            alignment: Alignment.bottomCenter,
            duration: reduced ? Duration.zero : QuietCurves.fast,
            curve: QuietCurves.easeOutExpo,
            child: Stack(
              alignment: Alignment.center,
              children: [
                AnimatedContainer(
                  duration: reduced ? Duration.zero : QuietCurves.fast,
                  curve: QuietCurves.easeOutExpo,
                  width: 38,
                  height: 38,
                  decoration: BoxDecoration(
                    color: isActive
                        ? accent.withValues(alpha: 0.18)
                        : isHovered
                            ? Colors.white.withValues(alpha: 0.10)
                            : Colors.white.withValues(alpha: 0.04),
                    borderRadius: BorderRadius.circular(11),
                    border: Border.all(
                      color: isActive
                          ? accent.withValues(alpha: 0.85)
                          : Colors.white.withValues(alpha: 0.08),
                    ),
                  ),
                  child: Icon(
                    destination.icon,
                    size: 19,
                    color: isActive ? accent : Colors.white.withValues(alpha: 0.85),
                  ),
                ),
                if (badgeCount > 0)
                  Positioned(
                    top: 2,
                    right: 4,
                    child: Container(
                      padding: const EdgeInsets.symmetric(horizontal: 5, vertical: 1),
                      decoration: BoxDecoration(
                        color: accent,
                        borderRadius: BorderRadius.circular(999),
                      ),
                      child: Text(
                        '$badgeCount',
                        style: qt.monoStyle.copyWith(
                          color: Colors.white,
                          fontSize: 9,
                          fontWeight: FontWeight.w700,
                        ),
                      ),
                    ),
                  ),
                Positioned(
                  bottom: 0,
                  child: AnimatedContainer(
                    duration: reduced ? Duration.zero : QuietCurves.fast,
                    width: isActive ? 12 : 0,
                    height: 3,
                    decoration: BoxDecoration(
                      color: accent,
                      borderRadius: BorderRadius.circular(999),
                    ),
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

class _CommandPaletteDialog extends StatefulWidget {
  const _CommandPaletteDialog({
    required this.viewModel,
    required this.onNavigate,
  });

  final StudioViewModel viewModel;
  final ValueChanged<AppDestination> onNavigate;

  @override
  State<_CommandPaletteDialog> createState() => _CommandPaletteDialogState();
}

class _CommandPaletteDialogState extends State<_CommandPaletteDialog> {
  String _query = '';

  @override
  Widget build(BuildContext context) {
    final qt = QuietTheme.of(context);
    final q = _query.trim().toLowerCase();
    final filtered = AppDestination.values.where((d) {
      if (q.isEmpty) return true;
      return d.label.toLowerCase().contains(q) ||
          d.shortLabel.toLowerCase().contains(q) ||
          d.indexTag.contains(q);
    }).toList();

    return Dialog(
      backgroundColor: qt.surface,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(18),
        side: BorderSide(color: qt.line),
      ),
      child: ConstrainedBox(
        constraints: const BoxConstraints(maxWidth: 520, maxHeight: 480),
        child: Padding(
          padding: const EdgeInsets.all(16),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              TextField(
                autofocus: true,
                style: qt.bodyStyle.copyWith(color: qt.ink, fontSize: 15),
                decoration: InputDecoration(
                  hintText: 'Jump to workspace module...',
                  hintStyle: qt.bodyStyle.copyWith(color: qt.inkDim),
                  prefixIcon: Icon(Icons.search_rounded, color: qt.accentOrange),
                  filled: true,
                  fillColor: qt.surfaceElevated,
                  border: OutlineInputBorder(
                    borderRadius: BorderRadius.circular(12),
                    borderSide: BorderSide(color: qt.line),
                  ),
                ),
                onChanged: (v) => setState(() => _query = v),
                onSubmitted: (_) {
                  if (filtered.isNotEmpty) widget.onNavigate(filtered.first);
                },
              ),
              const SizedBox(height: 12),
              Flexible(
                child: ListView.separated(
                  shrinkWrap: true,
                  itemCount: filtered.length,
                  separatorBuilder: (_, _) => const SizedBox(height: 4),
                  itemBuilder: (context, index) {
                    final d = filtered[index];
                    return ListTile(
                      shape: RoundedRectangleBorder(
                        borderRadius: BorderRadius.circular(10),
                      ),
                      leading: Icon(d.icon, color: qt.accentOrange, size: 20),
                      title: Text(
                        d.label,
                        style: qt.headingStyle.copyWith(fontSize: 14),
                      ),
                      trailing: Text(
                        d.indexTag,
                        style: qt.monoStyle.copyWith(fontSize: 11),
                      ),
                      onTap: () => widget.onNavigate(d),
                    );
                  },
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
