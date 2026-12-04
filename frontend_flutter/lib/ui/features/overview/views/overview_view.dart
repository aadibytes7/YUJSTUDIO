import 'dart:math' as math;

import 'package:material_ui/material_ui.dart';
import 'package:go_router/go_router.dart';

import '../../../../data/repositories/studio_repository.dart';
import '../../../../domain/models/studio_models.dart';
import '../../../core/motion/quiet_motion.dart';
import '../../../core/theme/quiet_tokens.dart';
import '../view_models/studio_view_model.dart';

class OverviewView extends StatelessWidget {
  const OverviewView({super.key, required this.viewModel});

  final StudioViewModel viewModel;

  @override
  Widget build(BuildContext context) {
    final qt = QuietTheme.of(context);
    return ListenableBuilder(
      listenable: viewModel,
      builder: (context, _) {
        final s = viewModel.snapshot;
        return SingleChildScrollView(
          padding: const EdgeInsets.only(top: 84, bottom: 112),
          child: Center(
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 1280),
              child: Padding(
                padding: const EdgeInsets.symmetric(horizontal: 20),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    if (viewModel.hasSectionErrors)
                      Padding(
                        padding: const EdgeInsets.only(bottom: 16),
                        child: Container(
                          padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
                          decoration: BoxDecoration(
                            color: qt.accentAmber.withValues(alpha: 0.12),
                            borderRadius: BorderRadius.circular(14),
                            border: Border.all(color: qt.accentAmber.withValues(alpha: 0.45)),
                          ),
                          child: Row(
                            children: [
                              Icon(Icons.warning_amber_rounded, color: qt.accentAmber, size: 18),
                              const SizedBox(width: 10),
                              Expanded(
                                child: Text(
                                  'Some live sections failed to load (${viewModel.sectionErrors.keys.join(", ")}).',
                                  style: qt.bodyStyle.copyWith(fontSize: 13, color: qt.ink),
                                ),
                              ),
                              const SizedBox(width: 10),
                              TextButton.icon(
                                onPressed: viewModel.isLoading ? null : viewModel.refresh,
                                icon: const Icon(Icons.refresh_rounded, size: 16),
                                label: const Text('Retry'),
                              ),
                            ],
                          ),
                        ),
                      ),
                    // 01 — EDITORIAL HERO + ORBITAL RADAR
                    QuietScrollReveal(
                      child: _EditorialHeroSection(
                        snapshot: s,
                        isLoading: viewModel.loadingAccounts || viewModel.loadingPipeline,
                        onPlan: () => context.go(AppDestination.planner.path),
                        onCreateCampaign: () => _showCreateCampaignDialog(context),
                        onConnections: () => context.go(AppDestination.settings.path),
                      ),
                    ),
                    const SizedBox(height: 22),

                    // 02 — PURE BLACK SIGNAL BAND: 4 REAL-RATIO KPI CARDS
                    QuietScrollReveal(
                      delay: const Duration(milliseconds: 60),
                      child: _SignalKpiBand(
                        snapshot: s,
                        isLoading: viewModel.loadingKpis,
                        onNavigate: (d) => context.go(d.path),
                      ),
                    ),
                    const SizedBox(height: 22),

                    // 03 — PULSE CHART + AI COPILOT & ACTIVITY FEED
                    QuietScrollReveal(
                      delay: const Duration(milliseconds: 120),
                      child: LayoutBuilder(
                        builder: (context, constraints) {
                          final wide = constraints.maxWidth >= 1020;
                          final pulseCard = _PulseChartPanel(
                            viewModel: viewModel,
                            onNavigate: (d) => context.go(d.path),
                          );
                          final sideStack = _SideIntelligenceStack(
                            snapshot: s,
                            isLoading: viewModel.loadingActivity,
                            onNavigate: (d) => context.go(d.path),
                          );
                          if (wide) {
                            return Row(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Expanded(flex: 12, child: pulseCard),
                                const SizedBox(width: 18),
                                SizedBox(width: 370, child: sideStack),
                              ],
                            );
                          }
                          return Column(
                            crossAxisAlignment: CrossAxisAlignment.stretch,
                            children: [
                              pulseCard,
                              const SizedBox(height: 18),
                              sideStack,
                            ],
                          );
                        },
                      ),
                    ),
                    const SizedBox(height: 22),

                    // 04 — WARM PAPER-CREAM POLARITY BAND: PIPELINE & HUMAN GATE
                    QuietScrollReveal(
                      delay: const Duration(milliseconds: 180),
                      child: _PaperWorkflowBand(
                        snapshot: s,
                        isLoading: viewModel.loadingPipeline,
                        onApproveDraft: viewModel.approveContent,
                        onOpenReviews: () => context.go(AppDestination.reviews.path),
                      ),
                    ),
                    const SizedBox(height: 16),
                    Text(
                      'YUJ STUDIO · EDITORIAL MOTION SYSTEM · REAL-DATA TELEMETRY',
                      textAlign: TextAlign.center,
                      style: qt.monoStyle.copyWith(fontSize: 10.5, color: qt.inkDim),
                    ),
                  ],
                ),
              ),
            ),
          ),
        );
      },
    );
  }

  Future<void> _showCreateCampaignDialog(BuildContext context) async {
    final nameCtrl = TextEditingController();
    var brand = 'yuj-foundation';
    var objective = 'awareness';
    final qt = QuietTheme.of(context);

    await showDialog<void>(
      context: context,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setModalState) => AlertDialog(
          backgroundColor: qt.surface,
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(18),
            side: BorderSide(color: qt.line),
          ),
          title: Text('Launch Campaign', style: qt.headingStyle),
          content: SizedBox(
            width: 400,
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                TextField(
                  controller: nameCtrl,
                  autofocus: true,
                  decoration: const InputDecoration(
                    labelText: 'Campaign name',
                    hintText: 'e.g. Winter Curiosity Series',
                    border: OutlineInputBorder(),
                  ),
                ),
                const SizedBox(height: 14),
                DropdownButtonFormField<String>(
                  initialValue: brand,
                  decoration: const InputDecoration(
                    labelText: 'Brand',
                    border: OutlineInputBorder(),
                  ),
                  items: const [
                    DropdownMenuItem(value: 'yuj-foundation', child: Text('YUJ Foundation')),
                    DropdownMenuItem(value: 'yuj-greenbuild', child: Text('YUJ GreenBuild')),
                    DropdownMenuItem(value: 'yuj-world', child: Text('YUJ World')),
                  ],
                  onChanged: (v) {
                    if (v != null) setModalState(() => brand = v);
                  },
                ),
                const SizedBox(height: 14),
                DropdownButtonFormField<String>(
                  initialValue: objective,
                  decoration: const InputDecoration(
                    labelText: 'Objective',
                    border: OutlineInputBorder(),
                  ),
                  items: const [
                    DropdownMenuItem(value: 'awareness', child: Text('Awareness')),
                    DropdownMenuItem(value: 'community', child: Text('Community')),
                    DropdownMenuItem(value: 'consideration', child: Text('Consideration')),
                  ],
                  onChanged: (v) {
                    if (v != null) setModalState(() => objective = v);
                  },
                ),
              ],
            ),
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.of(ctx).pop(),
              child: const Text('Cancel'),
            ),
            FilledButton(
              style: FilledButton.styleFrom(backgroundColor: qt.accentOrange),
              onPressed: () {
                viewModel.createCampaign(
                  name: nameCtrl.text,
                  brand: brand,
                  objective: objective,
                );
                Navigator.of(ctx).pop();
              },
              child: const Text('Create Campaign'),
            ),
          ],
        ),
      ),
    );
    nameCtrl.dispose();
  }
}

class _SectionSyncBar extends StatelessWidget {
  const _SectionSyncBar({required this.visible, this.color});

  final bool visible;
  final Color? color;

  @override
  Widget build(BuildContext context) {
    if (!visible) return const SizedBox.shrink();
    final qt = QuietTheme.of(context);
    return Padding(
      padding: const EdgeInsets.only(bottom: 10),
      child: ClipRRect(
        borderRadius: BorderRadius.circular(2),
        child: LinearProgressIndicator(
          minHeight: 2,
          color: color ?? qt.accentCyan,
          backgroundColor: (color ?? qt.accentCyan).withValues(alpha: 0.14),
        ),
      ),
    );
  }
}

class _EditorialHeroSection extends StatelessWidget {
  const _EditorialHeroSection({
    required this.snapshot,
    this.isLoading = false,
    required this.onPlan,
    required this.onCreateCampaign,
    required this.onConnections,
  });

  final StudioSnapshot snapshot;
  final bool isLoading;
  final VoidCallback onPlan;
  final VoidCallback onCreateCampaign;
  final VoidCallback onConnections;

  @override
  Widget build(BuildContext context) {
    final qt = QuietTheme.of(context);
    final failedCount = snapshot.jobs
        .where((j) => const {'failed', 'uncertain', 'dead_letter'}.contains(j.status))
        .length;

    return Container(
      padding: const EdgeInsets.all(28),
      decoration: BoxDecoration(
        color: qt.surface,
        borderRadius: BorderRadius.circular(20),
        border: Border.all(color: qt.line),
        gradient: RadialGradient(
          center: const Alignment(0.75, 0.0),
          radius: 1.1,
          colors: [
            qt.accentOrange.withValues(alpha: qt.isDark ? 0.11 : 0.08),
            qt.accentCyan.withValues(alpha: qt.isDark ? 0.05 : 0.03),
            qt.surface,
          ],
        ),
      ),
      child: LayoutBuilder(
        builder: (context, constraints) {
          final wide = constraints.maxWidth >= 820;
          final copy = Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              _SectionSyncBar(visible: isLoading, color: qt.accentOrange),
              // Editorial badge matching LearnLoop `[ 01 — LIVE WORKSPACE ]`
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
                decoration: BoxDecoration(
                  color: qt.signalBlack.withValues(alpha: qt.isDark ? 0.7 : 0.07),
                  borderRadius: BorderRadius.circular(999),
                  border: Border.all(color: qt.line),
                ),
                child: Row(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    QuietPulseDot(
                      color: failedCount > 0 ? qt.accentAmber : qt.accentOrange,
                      size: 7,
                    ),
                    const SizedBox(width: 8),
                    Flexible(
                      child: Text(
                        snapshot.mode == StudioMode.demo
                            ? '01 — PREVIEW WORKSPACE'
                            : failedCount > 0
                                ? '01 — $failedCount ITEM(S) NEED ATTENTION'
                                : '01 — YUJ INTELLIGENCE ONLINE',
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                        style: qt.monoStyle.copyWith(fontSize: 11, color: qt.ink),
                      ),
                    ),
                  ],
                ),
              ),
              const SizedBox(height: 18),
              Text.rich(
                TextSpan(
                  children: [
                    TextSpan(
                      text: 'YOUR MARKETING\nUNIVERSE, ',
                      style: qt.displayStyle.copyWith(
                        fontSize: wide ? 46 : 32,
                        letterSpacing: -1.6,
                        height: 0.94,
                      ),
                    ),
                    TextSpan(
                      text: 'IN SYNC.',
                      style: qt.displayStyle.copyWith(
                        fontSize: wide ? 46 : 32,
                        letterSpacing: -1.6,
                        height: 0.94,
                        color: qt.accentOrange,
                      ),
                    ),
                  ],
                ),
              ),
              const SizedBox(height: 14),
              ConstrainedBox(
                constraints: const BoxConstraints(maxWidth: 540),
                child: Text(
                  '${snapshot.userName} · ${snapshot.workspaceName}. From first editorial brief to verified Engine15 render, human approval, and measured impact—with zero noise.',
                  style: qt.bodyStyle.copyWith(fontSize: 15),
                ),
              ),
              const SizedBox(height: 22),
              Wrap(
                spacing: 12,
                runSpacing: 10,
                children: [
                  FilledButton.icon(
                    style: FilledButton.styleFrom(
                      backgroundColor: qt.accentOrange,
                      foregroundColor: Colors.white,
                      padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 15),
                      shape: RoundedRectangleBorder(
                        borderRadius: BorderRadius.circular(10),
                      ),
                    ),
                    onPressed: onCreateCampaign,
                    icon: const Icon(Icons.add_rounded, size: 18),
                    label: Row(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        Text(
                          'CREATE CAMPAIGN',
                          style: qt.monoStyle.copyWith(
                            color: Colors.white,
                            fontSize: 12,
                            fontWeight: FontWeight.w600,
                          ),
                        ),
                        const SizedBox(width: 6),
                        const Icon(Icons.arrow_outward_rounded, size: 15, color: Colors.white),
                      ],
                    ),
                  ),
                  OutlinedButton.icon(
                    style: OutlinedButton.styleFrom(
                      foregroundColor: qt.ink,
                      side: BorderSide(color: qt.line),
                      padding: const EdgeInsets.symmetric(horizontal: 18, vertical: 15),
                      shape: RoundedRectangleBorder(
                        borderRadius: BorderRadius.circular(10),
                      ),
                    ),
                    onPressed: onPlan,
                    icon: const Icon(Icons.calendar_today_rounded, size: 16),
                    label: Text(
                      'PLAN CONTENT',
                      style: qt.monoStyle.copyWith(color: qt.ink, fontSize: 12),
                    ),
                  ),
                ],
              ),
            ],
          );

          final radar = _OrbitalRadarWidget(
            accounts: snapshot.accounts,
            onTapCaption: onConnections,
          );

          if (wide) {
            return Row(
              crossAxisAlignment: CrossAxisAlignment.center,
              children: [
                Expanded(flex: 6, child: copy),
                const SizedBox(width: 24),
                SizedBox(width: 310, child: radar),
              ],
            );
          }
          return Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              copy,
              const SizedBox(height: 24),
              Center(child: SizedBox(width: 280, child: radar)),
            ],
          );
        },
      ),
    );
  }
}

class _OrbitalRadarWidget extends StatefulWidget {
  const _OrbitalRadarWidget({
    required this.accounts,
    required this.onTapCaption,
  });

  final List<AccountModel> accounts;
  final VoidCallback onTapCaption;

  @override
  State<_OrbitalRadarWidget> createState() => _OrbitalRadarWidgetState();
}

class _OrbitalRadarWidgetState extends State<_OrbitalRadarWidget>
    with SingleTickerProviderStateMixin {
  late final AnimationController _controller;

  @override
  void initState() {
    super.initState();
    _controller = AnimationController(
      vsync: this,
      duration: const Duration(seconds: 18),
    )..repeat();
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final qt = QuietTheme.of(context);
    final reduced = MediaQuery.disableAnimationsOf(context);
    final total = widget.accounts.length;
    final ready = widget.accounts.where((a) => a.ready).length;

    final grouped = <String, ({int total, int ready})>{};
    for (final a in widget.accounts) {
      final cur = grouped[a.platform] ?? (total: 0, ready: 0);
      grouped[a.platform] = (
        total: cur.total + 1,
        ready: cur.ready + (a.ready ? 1 : 0),
      );
    }
    final platforms = <String>{'instagram', 'facebook', 'linkedin', ...grouped.keys}.toList();

    return Column(
      mainAxisSize: MainAxisSize.min,
      children: [
        SizedBox(
          width: 260,
          height: 260,
          child: AnimatedBuilder(
            animation: _controller,
            builder: (context, _) {
              final phase = reduced ? 0.2 : _controller.value;
              return CustomPaint(
                painter: _OrbitalRadarPainter(
                  phase: phase,
                  platforms: platforms,
                  grouped: grouped,
                  qt: qt,
                ),
              );
            },
          ),
        ),
        const SizedBox(height: 6),
        TextButton(
          onPressed: widget.onTapCaption,
          style: TextButton.styleFrom(
            foregroundColor: qt.inkMuted,
            padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
          ),
          child: Text(
            total > 0
                ? '$ready of $total accounts ready · Manage connections'
                : 'No accounts connected · Connect an account',
            style: qt.monoStyle.copyWith(fontSize: 11),
          ),
        ),
      ],
    );
  }
}

class _OrbitalRadarPainter extends CustomPainter {
  const _OrbitalRadarPainter({
    required this.phase,
    required this.platforms,
    required this.grouped,
    required this.qt,
  });

  final double phase;
  final List<String> platforms;
  final Map<String, ({int total, int ready})> grouped;
  final QuietTheme qt;

  @override
  void paint(Canvas canvas, Size size) {
    final center = Offset(size.width / 2, size.height / 2);
    final maxR = size.width * 0.45;

    // Radar sweep cone
    final sweepAngle = phase * 2 * math.pi * 2;
    final sweepPaint = Paint()
      ..shader = SweepGradient(
        startAngle: 0,
        endAngle: math.pi / 3,
        colors: [
          qt.accentCyan.withValues(alpha: 0.0),
          qt.accentCyan.withValues(alpha: 0.22),
        ],
        transform: GradientRotation(sweepAngle),
      ).createShader(Rect.fromCircle(center: center, radius: maxR));
    canvas.drawArc(
      Rect.fromCircle(center: center, radius: maxR),
      sweepAngle,
      math.pi / 3,
      true,
      sweepPaint,
    );

    // Concentric rings
    for (final factor in [1.0, 0.80, 0.56, 0.34]) {
      final ringPaint = Paint()
        ..color = qt.accentCyan.withValues(alpha: factor == 1.0 || factor == 0.34 ? 0.16 : 0.30)
        ..style = PaintingStyle.stroke
        ..strokeWidth = 1;
      canvas.drawCircle(center, maxR * factor, ringPaint);
    }

    // Platform orbital nodes
    final radii = [maxR * 0.56, maxR * 0.80];
    for (var i = 0; i < platforms.length; i++) {
      final plat = platforms[i];
      final ring = i % 2;
      final dir = ring == 0 ? 1.0 : -0.65;
      final angle = -math.pi / 2 +
          (i * 2 * math.pi / platforms.length) +
          (phase * 2 * math.pi * dir);
      final pos = Offset(
        center.dx + radii[ring] * math.cos(angle),
        center.dy + radii[ring] * math.sin(angle),
      );
      final info = grouped[plat] ?? (total: 0, ready: 0);
      final live = info.ready > 0;

      // Link line to hub
      canvas.drawLine(
        center,
        pos,
        Paint()
          ..color = (live ? qt.accentCyan : qt.inkDim).withValues(alpha: live ? 0.35 : 0.16)
          ..strokeWidth = 1,
      );

      // Node circle
      canvas.drawCircle(
        pos,
        16,
        Paint()..color = qt.surface,
      );
      canvas.drawCircle(
        pos,
        16,
        Paint()
          ..color = live ? qt.accentCyan : qt.line
          ..style = PaintingStyle.stroke
          ..strokeWidth = 1.5,
      );

      final short = switch (plat) {
        'instagram' => 'IG',
        'facebook' => 'FB',
        'linkedin' => 'IN',
        'youtube' => 'YT',
        _ => plat.substring(0, math.min(2, plat.length)).toUpperCase(),
      };
      final tp = TextPainter(
        text: TextSpan(
          text: short,
          style: TextStyle(
            fontFamily: 'DM Mono',
            fontSize: 10,
            fontWeight: FontWeight.w700,
            color: live ? qt.accentCyan : qt.inkDim,
          ),
        ),
        textDirection: TextDirection.ltr,
      )..layout();
      tp.paint(canvas, pos - Offset(tp.width / 2, tp.height / 2));

      if (info.total > 0) {
        final badgePos = pos + const Offset(12, -12);
        canvas.drawCircle(badgePos, 7, Paint()..color = qt.accentOrange);
        final bp = TextPainter(
          text: TextSpan(
            text: '${info.total}',
            style: const TextStyle(
              fontFamily: 'DM Mono',
              fontSize: 8.5,
              fontWeight: FontWeight.w700,
              color: Colors.white,
            ),
          ),
          textDirection: TextDirection.ltr,
        )..layout();
        bp.paint(canvas, badgePos - Offset(bp.width / 2, bp.height / 2));
      }
    }

    // Center hub glow + Y badge
    canvas.drawCircle(
      center,
      36,
      Paint()
        ..shader = RadialGradient(
          colors: [
            qt.accentOrange.withValues(alpha: 0.48),
            qt.accentOrange.withValues(alpha: 0.0),
          ],
        ).createShader(Rect.fromCircle(center: center, radius: 36)),
    );
    canvas.drawCircle(center, 22, Paint()..color = qt.surface);
    canvas.drawCircle(
      center,
      22,
      Paint()
        ..color = qt.accentOrange
        ..style = PaintingStyle.stroke
        ..strokeWidth = 1.8,
    );
    final hubTp = TextPainter(
      text: TextSpan(
        text: 'Y',
        style: TextStyle(
          fontFamily: 'Space Grotesk',
          fontSize: 20,
          fontWeight: FontWeight.w700,
          color: qt.ink,
        ),
      ),
      textDirection: TextDirection.ltr,
    )..layout();
    hubTp.paint(canvas, center - Offset(hubTp.width / 2, hubTp.height / 2));
  }

  @override
  bool shouldRepaint(covariant _OrbitalRadarPainter oldDelegate) {
    return oldDelegate.phase != phase || oldDelegate.qt != qt;
  }
}

/// Pure Black Signal Band (`[ THE PULSE ]`) containing the 4 real-ratio KPI cards.
class _SignalKpiBand extends StatelessWidget {
  const _SignalKpiBand({
    required this.snapshot,
    this.isLoading = false,
    required this.onNavigate,
  });

  final StudioSnapshot snapshot;
  final bool isLoading;
  final ValueChanged<AppDestination> onNavigate;

  @override
  Widget build(BuildContext context) {
    final qt = QuietTheme.of(context);
    final activeCampaigns = snapshot.campaigns.where((c) => c.status == 'active').length;
    final drafts = snapshot.content.where((c) => c.status == 'draft').toList();
    final inFlight = snapshot.production
        .where((p) => const {'queued', 'waiting_import', 'dispatched', 'retry', 'rendering', 'accepted'}.contains(p.status))
        .length;
    final scheduledJobs = snapshot.jobs
        .where((j) => const {'scheduled', 'retry'}.contains(j.status))
        .toList();

    final campFlow = StudioRepository.computeFlow7Days(snapshot.campaigns, (c) => c.createdAt);
    final draftFlow = StudioRepository.computeFlow7Days(drafts, (c) => c.createdAt);
    final prodFlow = StudioRepository.computeFlow7Days(snapshot.production, (p) => p.createdAt);
    final ahead = StudioRepository.computeAhead7Days(scheduledJobs);

    final cards = [
      _KpiCardData(
        title: 'Active Campaigns',
        value: activeCampaigns,
        denominator: snapshot.campaigns.length,
        color: qt.accentCyan,
        icon: Icons.campaign_rounded,
        trendText: campFlow == null ? 'No history yet' : '${campFlow.current7d} new · 7d',
        buckets: campFlow?.buckets,
        destination: AppDestination.campaigns,
      ),
      _KpiCardData(
        title: 'Awaiting Approval',
        value: drafts.length,
        denominator: snapshot.content.length,
        color: qt.accentOrange,
        icon: Icons.schedule_rounded,
        trendText: draftFlow == null ? 'No history yet' : '${draftFlow.current7d} new · 7d',
        buckets: draftFlow?.buckets,
        destination: AppDestination.reviews,
      ),
      _KpiCardData(
        title: 'In-Flight Creative',
        value: inFlight,
        denominator: snapshot.production.length,
        color: qt.accentViolet,
        icon: Icons.auto_awesome_rounded,
        trendText: prodFlow == null ? 'No history yet' : '${prodFlow.current7d} started · 7d',
        buckets: prodFlow?.buckets,
        destination: AppDestination.creative,
      ),
      _KpiCardData(
        title: 'Scheduled Posts',
        value: scheduledJobs.length,
        denominator: snapshot.jobs.length,
        color: const Color(0xFF6EA8FF),
        icon: Icons.calendar_month_rounded,
        trendText: scheduledJobs.isEmpty ? 'None queued' : '${ahead.total} due next 7d',
        buckets: ahead.buckets,
        destination: AppDestination.calendar,
      ),
    ];

    return Container(
      padding: const EdgeInsets.all(20),
      decoration: BoxDecoration(
        color: qt.signalBlack,
        borderRadius: BorderRadius.circular(20),
        border: Border.all(color: qt.line),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          _SectionSyncBar(visible: isLoading, color: qt.accentCyan),
          Wrap(
            alignment: WrapAlignment.spaceBetween,
            crossAxisAlignment: WrapCrossAlignment.center,
            spacing: 12,
            runSpacing: 6,
            children: [
              Text(
                '[ THE SIGNALS — REAL RATIOS & 7D FLOWS ]',
                style: qt.monoStyle.copyWith(
                  color: Colors.white.withValues(alpha: 0.72),
                  fontSize: 11,
                ),
              ),
              Text(
                '${snapshot.accounts.length} CHANNELS',
                style: qt.monoStyle.copyWith(
                  color: qt.accentOrange,
                  fontSize: 11,
                ),
              ),
            ],
          ),
          const SizedBox(height: 16),
          LayoutBuilder(
            builder: (context, constraints) {
              if (!constraints.hasBoundedWidth || constraints.maxWidth <= 0) {
                return const SizedBox.shrink();
              }
              final cols = constraints.maxWidth >= 980
                  ? 4
                  : constraints.maxWidth >= 560
                      ? 2
                      : 1;
              final itemWidth = ((constraints.maxWidth - (cols - 1) * 14) / cols)
                  .clamp(0.0, constraints.maxWidth);
              return Wrap(
                spacing: 14,
                runSpacing: 14,
                children: [
                  for (final card in cards)
                    SizedBox(
                      width: itemWidth,
                      child: _KpiSignalCard(
                        data: card,
                        onTap: () => onNavigate(card.destination),
                      ),
                    ),
                ],
              );
            },
          ),
        ],
      ),
    );
  }
}

class _KpiCardData {
  const _KpiCardData({
    required this.title,
    required this.value,
    required this.denominator,
    required this.color,
    required this.icon,
    required this.trendText,
    required this.buckets,
    required this.destination,
  });

  final String title;
  final int value;
  final int denominator;
  final Color color;
  final IconData icon;
  final String trendText;
  final List<double>? buckets;
  final AppDestination destination;
}

class _KpiSignalCard extends StatelessWidget {
  const _KpiSignalCard({required this.data, required this.onTap});

  final _KpiCardData data;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final qt = QuietTheme.of(context);
    final pct = data.denominator > 0
        ? (data.value / data.denominator).clamp(0.0, 1.0)
        : 0.0;

    return QuietHoverSurface(
      backgroundColor: const Color(0xFF141416),
      borderColor: const Color(0xFF28282E),
      hoverBorderColor: data.color.withValues(alpha: 0.8),
      padding: const EdgeInsets.all(16),
      semanticLabel: '${data.title}: ${data.value}. ${data.trendText}',
      onTap: onTap,
      child: Row(
        children: [
          SizedBox(
            width: 52,
            height: 52,
            child: TweenAnimationBuilder<double>(
              tween: Tween<double>(begin: 0, end: pct),
              duration: QuietCurves.slow,
              curve: QuietCurves.easeOutExpo,
              builder: (context, animPct, child) => CustomPaint(
                painter: _RingPainter(
                  progress: animPct,
                  color: data.color,
                  trackColor: const Color(0xFF2A2A32),
                ),
                child: child,
              ),
              child: Center(
                child: Icon(data.icon, size: 19, color: data.color),
              ),
            ),
          ),
          const SizedBox(width: 14),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  data.title,
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: qt.bodyStyle.copyWith(
                    color: Colors.white.withValues(alpha: 0.72),
                    fontSize: 12.5,
                  ),
                ),
                const SizedBox(height: 2),
                QuietAnimatedCounter(
                  value: data.value,
                  style: qt.headingStyle.copyWith(
                    color: Colors.white,
                    fontSize: 28,
                    height: 1.1,
                  ),
                ),
                const SizedBox(height: 4),
                Row(
                  children: [
                    Expanded(
                      child: Text(
                        data.trendText,
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                        style: qt.monoStyle.copyWith(
                          color: data.color,
                          fontSize: 10.5,
                        ),
                      ),
                    ),
                    SizedBox(
                      width: 44,
                      height: 16,
                      child: CustomPaint(
                        painter: _SparklinePainter(
                          buckets: data.buckets ?? const [],
                          color: data.color,
                        ),
                      ),
                    ),
                  ],
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}

class _RingPainter extends CustomPainter {
  const _RingPainter({
    required this.progress,
    required this.color,
    required this.trackColor,
  });

  final double progress;
  final Color color;
  final Color trackColor;

  @override
  void paint(Canvas canvas, Size size) {
    final center = Offset(size.width / 2, size.height / 2);
    final radius = (size.shortestSide - 6) / 2;
    canvas.drawCircle(
      center,
      radius,
      Paint()
        ..color = trackColor
        ..style = PaintingStyle.stroke
        ..strokeWidth = 4.2,
    );
    if (progress > 0) {
      canvas.drawArc(
        Rect.fromCircle(center: center, radius: radius),
        -math.pi / 2,
        2 * math.pi * progress,
        false,
        Paint()
          ..color = color
          ..style = PaintingStyle.stroke
          ..strokeWidth = 4.2
          ..strokeCap = StrokeCap.round,
      );
    }
  }

  @override
  bool shouldRepaint(covariant _RingPainter old) =>
      old.progress != progress || old.color != color;
}

class _SparklinePainter extends CustomPainter {
  const _SparklinePainter({required this.buckets, required this.color});

  final List<double> buckets;
  final Color color;

  @override
  void paint(Canvas canvas, Size size) {
    final hasData = buckets.any((v) => v > 0);
    if (!hasData) {
      canvas.drawLine(
        Offset(2, size.height / 2),
        Offset(size.width - 2, size.height / 2),
        Paint()
          ..color = color.withValues(alpha: 0.35)
          ..strokeWidth = 1.5,
      );
      return;
    }
    final peak = buckets.reduce(math.max);
    final path = Path();
    for (var i = 0; i < buckets.length; i++) {
      final x = 2 + (i / (buckets.length - 1)) * (size.width - 4);
      final y = size.height - 2 - (buckets[i] / peak) * (size.height - 4);
      if (i == 0) {
        path.moveTo(x, y);
      } else {
        final prevX = 2 + ((i - 1) / (buckets.length - 1)) * (size.width - 4);
        final prevY = size.height - 2 - (buckets[i - 1] / peak) * (size.height - 4);
        final cx = (prevX + x) / 2;
        path.cubicTo(cx, prevY, cx, y, x, y);
      }
    }
    canvas.drawPath(
      path,
      Paint()
        ..color = color
        ..style = PaintingStyle.stroke
        ..strokeWidth = 1.8
        ..strokeCap = StrokeCap.round,
    );
  }

  @override
  bool shouldRepaint(covariant _SparklinePainter old) =>
      old.buckets != buckets || old.color != color;
}

class _PulseChartPanel extends StatelessWidget {
  const _PulseChartPanel({
    required this.viewModel,
    required this.onNavigate,
  });

  final StudioViewModel viewModel;
  final ValueChanged<AppDestination> onNavigate;

  @override
  Widget build(BuildContext context) {
    final qt = QuietTheme.of(context);
    final s = viewModel.snapshot;
    final pts = s.insights.timeSeries;
    final vis = viewModel.pulseSeries;

    return Container(
      padding: const EdgeInsets.all(22),
      decoration: BoxDecoration(
        color: qt.surface,
        borderRadius: BorderRadius.circular(20),
        border: Border.all(color: qt.line),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          _SectionSyncBar(visible: viewModel.loadingAnalytics, color: qt.accentOrange),
          Wrap(
            alignment: WrapAlignment.spaceBetween,
            crossAxisAlignment: WrapCrossAlignment.center,
            spacing: 12,
            runSpacing: 10,
            children: [
              Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    'Marketing Operations Pulse',
                    style: qt.headingStyle.copyWith(fontSize: 19),
                  ),
                  const SizedBox(height: 2),
                  Text(
                    'Reach, views & engagement from published posts',
                    style: qt.bodyStyle.copyWith(fontSize: 13),
                  ),
                ],
              ),
              Row(
                mainAxisSize: MainAxisSize.min,
                children: [
                  PopupMenuButton<int>(
                    initialValue: viewModel.pulsePeriodDays,
                    onSelected: viewModel.setPulsePeriod,
                    itemBuilder: (_) => const [
                      PopupMenuItem(value: 7, child: Text('Last 7 Days')),
                      PopupMenuItem(value: 30, child: Text('Last 30 Days')),
                      PopupMenuItem(value: 90, child: Text('Last 90 Days')),
                    ],
                    child: Container(
                      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 7),
                      decoration: BoxDecoration(
                        color: qt.surfaceElevated,
                        borderRadius: BorderRadius.circular(10),
                        border: Border.all(color: qt.line),
                      ),
                      child: Row(
                        mainAxisSize: MainAxisSize.min,
                        children: [
                          Icon(Icons.calendar_today_rounded, size: 14, color: qt.inkMuted),
                          const SizedBox(width: 8),
                          Text(
                            'Last ${viewModel.pulsePeriodDays} Days ▾',
                            style: qt.monoStyle.copyWith(fontSize: 11.5, color: qt.ink),
                          ),
                        ],
                      ),
                    ),
                  ),
                ],
              ),
            ],
          ),
          const SizedBox(height: 14),

          // High-contrast series toggle pills (verified legible in both dark & light themes!)
          Wrap(
            spacing: 8,
            runSpacing: 8,
            children: [
              _SeriesPill(
                label: 'Reach',
                color: qt.accentOrange,
                active: vis['reach'] ?? false,
                onTap: () => viewModel.togglePulseSeries('reach'),
              ),
              _SeriesPill(
                label: 'Views',
                color: qt.accentCyan,
                active: vis['views'] ?? false,
                onTap: () => viewModel.togglePulseSeries('views'),
              ),
              _SeriesPill(
                label: 'Engagement',
                color: qt.accentViolet,
                active: vis['eng'] ?? false,
                onTap: () => viewModel.togglePulseSeries('eng'),
              ),
            ],
          ),
          const SizedBox(height: 18),

          if (pts.isEmpty)
            Container(
              height: 250,
              alignment: Alignment.center,
              decoration: BoxDecoration(
                color: qt.surfaceElevated,
                borderRadius: BorderRadius.circular(14),
                border: Border.all(color: qt.line),
              ),
              child: Padding(
                padding: const EdgeInsets.all(24),
                child: Column(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    Text(
                      s.accounts.isEmpty
                          ? 'Connect an account to start measuring'
                          : 'No published posts in this window yet',
                      style: qt.headingStyle.copyWith(fontSize: 16),
                    ),
                    const SizedBox(height: 6),
                    Text(
                      'Reach and engagement appear here once published posts report metrics.',
                      textAlign: TextAlign.center,
                      style: qt.bodyStyle.copyWith(fontSize: 13),
                    ),
                    const SizedBox(height: 12),
                    OutlinedButton(
                      onPressed: () => onNavigate(
                        s.accounts.isEmpty ? AppDestination.settings : AppDestination.planner,
                      ),
                      child: Text(s.accounts.isEmpty ? 'Open Connections' : 'Plan Content'),
                    ),
                  ],
                ),
              ),
            )
          else
            _InteractivePulseCanvas(
              points: pts,
              seriesState: vis,
              hoveredIndex: viewModel.hoveredPulseIndex,
              onHoverIndex: viewModel.setHoveredPulseIndex,
            ),
        ],
      ),
    );
  }
}

class _SeriesPill extends StatelessWidget {
  const _SeriesPill({
    required this.label,
    required this.color,
    required this.active,
    required this.onTap,
  });

  final String label;
  final Color color;
  final bool active;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final qt = QuietTheme.of(context);
    return InkWell(
      key: Key('pulse_toggle_${label.toLowerCase()}'),
      borderRadius: BorderRadius.circular(999),
      onTap: onTap,
      child: AnimatedContainer(
        duration: QuietCurves.fast,
        curve: QuietCurves.easeOutExpo,
        padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
        decoration: BoxDecoration(
          borderRadius: BorderRadius.circular(999),
          color: active ? color.withValues(alpha: 0.14) : Colors.transparent,
          border: Border.all(
            color: active ? color.withValues(alpha: 0.65) : qt.line,
          ),
        ),
        child: Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            Container(
              width: 8,
              height: 8,
              decoration: BoxDecoration(
                shape: BoxShape.circle,
                color: color.withValues(alpha: active ? 1.0 : 0.35),
              ),
            ),
            const SizedBox(width: 7),
            Text(
              label,
              style: qt.bodyStyle.copyWith(
                fontSize: 12.5,
                fontWeight: active ? FontWeight.w600 : FontWeight.w400,
                color: active ? qt.ink : qt.inkMuted,
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _InteractivePulseCanvas extends StatelessWidget {
  const _InteractivePulseCanvas({
    required this.points,
    required this.seriesState,
    required this.hoveredIndex,
    required this.onHoverIndex,
  });

  final List<TimeSeriesPoint> points;
  final Map<String, bool> seriesState;
  final int? hoveredIndex;
  final ValueChanged<int?> onHoverIndex;

  @override
  Widget build(BuildContext context) {
    final qt = QuietTheme.of(context);
    final activeIdx = (hoveredIndex != null && hoveredIndex! >= 0 && hoveredIndex! < points.length)
        ? hoveredIndex!
        : points.length - 1;
    final activePoint = points[activeIdx];

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        // Live readout bar so mobile & desktop always have zero-clipping telemetry inspection
        Container(
          padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
          decoration: BoxDecoration(
            color: qt.surfaceElevated,
            borderRadius: BorderRadius.circular(12),
            border: Border.all(color: qt.line),
          ),
          child: Wrap(
            spacing: 16,
            runSpacing: 6,
            crossAxisAlignment: WrapCrossAlignment.center,
            children: [
              Text(
                activePoint.date.toUpperCase(),
                style: qt.monoStyle.copyWith(color: qt.ink, fontSize: 11.5),
              ),
              if (seriesState['reach'] == true && activePoint.reach != null)
                _MetricReadout(
                  label: 'Reach',
                  value: activePoint.reach!.round().toString(),
                  color: qt.accentOrange,
                ),
              if (seriesState['views'] == true && activePoint.views != null)
                _MetricReadout(
                  label: 'Views',
                  value: activePoint.views!.round().toString(),
                  color: qt.accentCyan,
                ),
              if (seriesState['eng'] == true && activePoint.computedEngagement != null)
                _MetricReadout(
                  label: 'Engagement',
                  value: activePoint.computedEngagement!.round().toString(),
                  color: qt.accentViolet,
                ),
            ],
          ),
        ),
        const SizedBox(height: 12),
        SizedBox(
          height: 230,
          child: LayoutBuilder(
            builder: (context, constraints) {
              void selectAt(double dx) {
                if (points.length <= 1) return;
                const pad = 42.0;
                final usable = (constraints.maxWidth - pad * 2).clamp(1.0, double.infinity);
                final frac = ((dx - pad) / usable).clamp(0.0, 1.0);
                final idx = (frac * (points.length - 1)).round();
                onHoverIndex(idx);
              }

              return MouseRegion(
                cursor: SystemMouseCursors.precise,
                onHover: (ev) => selectAt(ev.localPosition.dx),
                child: GestureDetector(
                  onTapDown: (ev) => selectAt(ev.localPosition.dx),
                  child: CustomPaint(
                    painter: _PulseChartPainter(
                      points: points,
                      seriesState: seriesState,
                      activeIndex: activeIdx,
                      qt: qt,
                    ),
                  ),
                ),
              );
            },
          ),
        ),
      ],
    );
  }
}

class _MetricReadout extends StatelessWidget {
  const _MetricReadout({
    required this.label,
    required this.value,
    required this.color,
  });

  final String label;
  final String value;
  final Color color;

  @override
  Widget build(BuildContext context) {
    final qt = QuietTheme.of(context);
    return Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        Container(
          width: 7,
          height: 7,
          decoration: BoxDecoration(shape: BoxShape.circle, color: color),
        ),
        const SizedBox(width: 6),
        Text(
          '$label: ',
          style: qt.bodyStyle.copyWith(fontSize: 12, color: qt.inkMuted),
        ),
        Text(
          value,
          style: qt.monoStyle.copyWith(
            fontSize: 12,
            fontWeight: FontWeight.w700,
            color: qt.ink,
          ),
        ),
      ],
    );
  }
}

class _PulseChartPainter extends CustomPainter {
  const _PulseChartPainter({
    required this.points,
    required this.seriesState,
    required this.activeIndex,
    required this.qt,
  });

  final List<TimeSeriesPoint> points;
  final Map<String, bool> seriesState;
  final int activeIndex;
  final QuietTheme qt;

  @override
  void paint(Canvas canvas, Size size) {
    const leftPad = 42.0;
    const rightPad = 18.0;
    const topPad = 14.0;
    const bottomPad = 28.0;
    final plotW = size.width - leftPad - rightPad;
    final plotH = size.height - topPad - bottomPad;
    if (plotW <= 0 || plotH <= 0 || points.isEmpty) return;

    final seriesDefs = <({String key, Color color, double? Function(TimeSeriesPoint) value})>[
      if (seriesState['reach'] == true) (key: 'reach', color: qt.accentOrange, value: (p) => p.reach),
      if (seriesState['views'] == true) (key: 'views', color: qt.accentCyan, value: (p) => p.views),
      if (seriesState['eng'] == true) (key: 'eng', color: qt.accentViolet, value: (p) => p.computedEngagement),
    ];

    var peak = 10.0;
    for (final s in seriesDefs) {
      for (final p in points) {
        final v = s.value(p);
        if (v != null && v > peak) peak = v;
      }
    }
    peak = peak * 1.15;

    // Horizontal gridlines & Y labels
    final gridPaint = Paint()
      ..color = qt.line
      ..strokeWidth = 1;
    for (var i = 0; i <= 3; i++) {
      final frac = i / 3;
      final y = topPad + plotH * (1 - frac);
      canvas.drawLine(Offset(leftPad, y), Offset(size.width - rightPad, y), gridPaint);
      final val = (peak * frac).round();
      final label = val >= 1000 ? '${(val / 1000).toStringAsFixed(1)}k' : '$val';
      final tp = TextPainter(
        text: TextSpan(
          text: label,
          style: TextStyle(fontFamily: 'DM Mono', fontSize: 10, color: qt.inkDim),
        ),
        textDirection: TextDirection.ltr,
      )..layout();
      tp.paint(canvas, Offset(leftPad - tp.width - 8, y - tp.height / 2));
    }

    // X labels
    for (var i = 0; i < points.length; i++) {
      final x = points.length == 1
          ? leftPad + plotW / 2
          : leftPad + (i / (points.length - 1)) * plotW;
      final tp = TextPainter(
        text: TextSpan(
          text: points[i].date,
          style: TextStyle(
            fontFamily: 'DM Mono',
            fontSize: 10,
            color: i == activeIndex ? qt.ink : qt.inkDim,
            fontWeight: i == activeIndex ? FontWeight.w700 : FontWeight.w400,
          ),
        ),
        textDirection: TextDirection.ltr,
      )..layout();
      tp.paint(canvas, Offset(x - tp.width / 2, size.height - bottomPad + 8));
    }

    // Active vertical hairline
    final activeX = points.length == 1
        ? leftPad + plotW / 2
        : leftPad + (activeIndex / (points.length - 1)) * plotW;
    canvas.drawLine(
      Offset(activeX, topPad),
      Offset(activeX, topPad + plotH),
      Paint()
        ..color = qt.inkDim.withValues(alpha: 0.4)
        ..strokeWidth = 1,
    );

    for (final s in seriesDefs) {
      final coords = <Offset>[];
      for (var i = 0; i < points.length; i++) {
        final v = s.value(points[i]);
        if (v == null) continue;
        final x = points.length == 1
            ? leftPad + plotW / 2
            : leftPad + (i / (points.length - 1)) * plotW;
        final y = topPad + plotH - (v / peak) * plotH;
        coords.add(Offset(x, y));
      }
      if (coords.isEmpty) continue;

      final linePath = Path()..moveTo(coords.first.dx, coords.first.dy);
      for (var i = 1; i < coords.length; i++) {
        final prev = coords[i - 1];
        final cur = coords[i];
        final cx = (prev.dx + cur.dx) / 2;
        linePath.cubicTo(cx, prev.dy, cx, cur.dy, cur.dx, cur.dy);
      }

      if (coords.length >= 2) {
        final areaPath = Path.from(linePath)
          ..lineTo(coords.last.dx, topPad + plotH)
          ..lineTo(coords.first.dx, topPad + plotH)
          ..close();
        canvas.drawPath(
          areaPath,
          Paint()
            ..shader = LinearGradient(
              begin: Alignment.topCenter,
              end: Alignment.bottomCenter,
              colors: [
                s.color.withValues(alpha: 0.24),
                s.color.withValues(alpha: 0.0),
              ],
            ).createShader(Rect.fromLTWH(leftPad, topPad, plotW, plotH)),
        );
      }

      canvas.drawPath(
        linePath,
        Paint()
          ..color = s.color
          ..style = PaintingStyle.stroke
          ..strokeWidth = 2.4
          ..strokeCap = StrokeCap.round,
      );

      for (var i = 0; i < coords.length; i++) {
        final pt = coords[i];
        final isActive = i == activeIndex;
        canvas.drawCircle(pt, isActive ? 5.5 : 3.5, Paint()..color = qt.surface);
        canvas.drawCircle(
          pt,
          isActive ? 5.5 : 3.5,
          Paint()
            ..color = s.color
            ..style = PaintingStyle.stroke
            ..strokeWidth = isActive ? 2.6 : 2.0,
        );
      }
    }
  }

  @override
  bool shouldRepaint(covariant _PulseChartPainter old) =>
      old.points != points ||
      old.activeIndex != activeIndex ||
      old.seriesState != seriesState ||
      old.qt != qt;
}

class _SideIntelligenceStack extends StatelessWidget {
  const _SideIntelligenceStack({
    required this.snapshot,
    this.isLoading = false,
    required this.onNavigate,
  });

  final StudioSnapshot snapshot;
  final bool isLoading;
  final ValueChanged<AppDestination> onNavigate;

  @override
  Widget build(BuildContext context) {
    final qt = QuietTheme.of(context);
    final insights = StudioRepository.buildCopilotInsights(snapshot);
    final lead = insights.firstOrNull;
    final rest = insights.skip(1).take(3).toList();

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        _SectionSyncBar(visible: isLoading, color: qt.accentCyan),
        // AI Copilot Panel
        Container(
          padding: const EdgeInsets.all(20),
          decoration: BoxDecoration(
            color: qt.surface,
            borderRadius: BorderRadius.circular(20),
            border: Border.all(color: qt.line),
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  Expanded(
                    child: Row(
                      children: [
                        Icon(Icons.auto_awesome_rounded, size: 17, color: qt.accentCyan),
                        const SizedBox(width: 8),
                        Expanded(
                          child: Text(
                            'YUJ AI Copilot',
                            maxLines: 1,
                            overflow: TextOverflow.ellipsis,
                            style: qt.headingStyle.copyWith(fontSize: 15),
                          ),
                        ),
                      ],
                    ),
                  ),
                  const SizedBox(width: 8),
                  Container(
                    padding: const EdgeInsets.symmetric(horizontal: 9, vertical: 3),
                    decoration: BoxDecoration(
                      color: qt.accentCyan.withValues(alpha: 0.12),
                      borderRadius: BorderRadius.circular(999),
                      border: Border.all(color: qt.accentCyan.withValues(alpha: 0.3)),
                    ),
                    child: Text(
                      '${insights.length} INSIGHTS',
                      style: qt.monoStyle.copyWith(color: qt.accentCyan, fontSize: 10),
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 14),
              if (lead == null)
                Text(
                  'No actions needed right now. Insights appear as drafts, jobs, and metrics arrive.',
                  style: qt.bodyStyle.copyWith(fontSize: 13),
                )
              else ...[
                Text(lead.title, style: qt.headingStyle.copyWith(fontSize: 17)),
                const SizedBox(height: 6),
                Text(lead.body, style: qt.bodyStyle.copyWith(fontSize: 13)),
                const SizedBox(height: 8),
                Text(lead.evidence, style: qt.monoStyle.copyWith(fontSize: 10.5)),
                const SizedBox(height: 10),
                TextButton(
                  onPressed: () => onNavigate(lead.destination),
                  style: TextButton.styleFrom(
                    foregroundColor: qt.accentOrange,
                    padding: EdgeInsets.zero,
                  ),
                  child: Row(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      Text(
                        lead.cta.toUpperCase(),
                        style: qt.monoStyle.copyWith(
                          color: qt.accentOrange,
                          fontSize: 11.5,
                          fontWeight: FontWeight.w700,
                        ),
                      ),
                      const SizedBox(width: 5),
                      Icon(Icons.arrow_forward_rounded, size: 14, color: qt.accentOrange),
                    ],
                  ),
                ),
                if (rest.isNotEmpty) ...[
                  Divider(color: qt.line, height: 22),
                  for (final r in rest)
                    InkWell(
                      borderRadius: BorderRadius.circular(10),
                      onTap: () => onNavigate(r.destination),
                      child: Padding(
                        padding: const EdgeInsets.symmetric(vertical: 7, horizontal: 6),
                        child: Row(
                          children: [
                            Container(
                              width: 7,
                              height: 7,
                              decoration: BoxDecoration(
                                shape: BoxShape.circle,
                                color: r.accentHex,
                              ),
                            ),
                            const SizedBox(width: 10),
                            Expanded(
                              child: Column(
                                crossAxisAlignment: CrossAxisAlignment.start,
                                children: [
                                  Text(
                                    r.title,
                                    style: qt.bodyStyle.copyWith(
                                      color: qt.ink,
                                      fontSize: 12.5,
                                      fontWeight: FontWeight.w600,
                                    ),
                                  ),
                                  Text(
                                    r.evidence,
                                    style: qt.monoStyle.copyWith(fontSize: 10),
                                  ),
                                ],
                              ),
                            ),
                            Icon(Icons.arrow_forward_rounded, size: 15, color: qt.inkMuted),
                          ],
                        ),
                      ),
                    ),
                ],
              ],
              const SizedBox(height: 8),
              Text(
                'Computed locally from workspace data.',
                style: qt.monoStyle.copyWith(fontSize: 10, color: qt.inkDim),
              ),
            ],
          ),
        ),
        const SizedBox(height: 16),

        // Campaign Activity Feed
        Container(
          padding: const EdgeInsets.all(20),
          decoration: BoxDecoration(
            color: qt.surface,
            borderRadius: BorderRadius.circular(20),
            border: Border.all(color: qt.line),
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  Expanded(
                    child: Row(
                      children: [
                        Icon(Icons.layers_rounded, size: 17, color: qt.accentOrange),
                        const SizedBox(width: 8),
                        Expanded(
                          child: Text(
                            'Campaign Activity',
                            maxLines: 1,
                            overflow: TextOverflow.ellipsis,
                            style: qt.headingStyle.copyWith(fontSize: 15),
                          ),
                        ),
                      ],
                    ),
                  ),
                  const SizedBox(width: 8),
                  Text(
                    '${snapshot.content.length} ASSETS',
                    style: qt.monoStyle.copyWith(fontSize: 10.5),
                  ),
                ],
              ),
              const SizedBox(height: 12),
              if (snapshot.events.isEmpty)
                Text('No recent workspace events.', style: qt.bodyStyle.copyWith(fontSize: 13))
              else
                for (final ev in snapshot.events.take(4))
                  Padding(
                    padding: const EdgeInsets.symmetric(vertical: 5),
                    child: Row(
                      children: [
                        Expanded(
                          child: Text(
                            ev.action,
                            style: qt.bodyStyle.copyWith(color: qt.ink, fontSize: 12.5),
                          ),
                        ),
                        Text(
                          _relativeTime(ev.timestamp),
                          style: qt.monoStyle.copyWith(fontSize: 10.5),
                        ),
                      ],
                    ),
                  ),
            ],
          ),
        ),
      ],
    );
  }

  static String _relativeTime(DateTime t) {
    final diff = DateTime.now().difference(t);
    if (diff.inMinutes < 1) return 'just now';
    if (diff.inHours < 1) return '${diff.inMinutes}m ago';
    if (diff.inDays < 1) return '${diff.inHours}h ago';
    return '${diff.inDays}d ago';
  }
}

/// High-contrast Warm Paper-Cream editorial section (`DESIGNED TO DISAPPEAR` polarity flip).
class _PaperWorkflowBand extends StatelessWidget {
  const _PaperWorkflowBand({
    required this.snapshot,
    this.isLoading = false,
    required this.onApproveDraft,
    required this.onOpenReviews,
  });

  final StudioSnapshot snapshot;
  final bool isLoading;
  final ValueChanged<String> onApproveDraft;
  final VoidCallback onOpenReviews;

  @override
  Widget build(BuildContext context) {
    final qt = QuietTheme.of(context);
    final drafts = snapshot.content.where((c) => c.status == 'draft').toList();
    const stages = [
      ('01', 'BRIEF', 'Campaign goal'),
      ('02', 'PLAN', 'Weekly editorial slots'),
      ('03', 'ENGINE15', 'Deterministic render'),
      ('04', 'HUMAN GATE', 'Explicit approval'),
      ('05', 'PUBLISH', 'Verified dispatch'),
    ];

    return Container(
      padding: const EdgeInsets.all(26),
      decoration: BoxDecoration(
        color: qt.paperCream,
        borderRadius: BorderRadius.circular(20),
        border: Border.all(color: qt.line),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          _SectionSyncBar(visible: isLoading, color: qt.accentCyan),
          Wrap(
            alignment: WrapAlignment.spaceBetween,
            crossAxisAlignment: WrapCrossAlignment.center,
            spacing: 12,
            runSpacing: 6,
            children: [
              Text(
                '[ THE WORKFLOW — ZERO UNAPPROVED PUBLISH ]',
                style: qt.monoStyle.copyWith(color: qt.paperSubtle, fontSize: 11),
              ),
              TextButton(
                onPressed: onOpenReviews,
                child: Row(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    Text(
                      'OPEN REVIEW QUEUE',
                      style: qt.monoStyle.copyWith(
                        color: qt.accentOrange,
                        fontSize: 11,
                        fontWeight: FontWeight.w700,
                      ),
                    ),
                    const SizedBox(width: 5),
                    Icon(Icons.arrow_forward_rounded, size: 14, color: qt.accentOrange),
                  ],
                ),
              ),
            ],
          ),
          const SizedBox(height: 12),
          LayoutBuilder(
            builder: (context, constraints) {
              if (!constraints.hasBoundedWidth || constraints.maxWidth <= 0) {
                return const SizedBox.shrink();
              }
              final cols = constraints.maxWidth >= 900
                  ? 5
                  : constraints.maxWidth >= 420
                      ? 2
                      : 1;
              final w = ((constraints.maxWidth - (cols - 1) * 12) / cols)
                  .clamp(0.0, constraints.maxWidth);
              return Wrap(
                spacing: 12,
                runSpacing: 12,
                children: [
                  for (final st in stages)
                    Container(
                      width: w,
                      padding: const EdgeInsets.all(14),
                      decoration: BoxDecoration(
                        color: qt.paperInk.withValues(alpha: 0.05),
                        borderRadius: BorderRadius.circular(12),
                        border: Border.all(color: qt.paperInk.withValues(alpha: 0.12)),
                      ),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            st.$1,
                            style: qt.monoStyle.copyWith(color: qt.accentOrange, fontSize: 11),
                          ),
                          const SizedBox(height: 6),
                          Text(
                            st.$2,
                            style: qt.headingStyle.copyWith(color: qt.paperInk, fontSize: 14),
                          ),
                          const SizedBox(height: 2),
                          Text(
                            st.$3,
                            style: qt.bodyStyle.copyWith(color: qt.paperSubtle, fontSize: 12),
                          ),
                        ],
                      ),
                    ),
                ],
              );
            },
          ),
          if (drafts.isNotEmpty) ...[
            const SizedBox(height: 20),
            Text(
              'NEEDS YOUR DECISION (${drafts.length})',
              style: qt.monoStyle.copyWith(color: qt.paperSubtle, fontSize: 11),
            ),
            const SizedBox(height: 10),
            for (final d in drafts.take(2))
              Padding(
                padding: const EdgeInsets.only(bottom: 10),
                child: Container(
                  padding: const EdgeInsets.all(14),
                  decoration: BoxDecoration(
                    color: qt.paperInk.withValues(alpha: 0.04),
                    borderRadius: BorderRadius.circular(12),
                    border: Border.all(color: qt.paperInk.withValues(alpha: 0.14)),
                  ),
                  child: Row(
                    children: [
                      Expanded(
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(
                              '${d.platform.toUpperCase()} · ${d.format}',
                              style: qt.monoStyle.copyWith(color: qt.accentOrange, fontSize: 10.5),
                            ),
                            const SizedBox(height: 4),
                            Text(
                              d.caption,
                              maxLines: 2,
                              overflow: TextOverflow.ellipsis,
                              style: qt.bodyStyle.copyWith(
                                color: qt.paperInk,
                                fontSize: 13.5,
                                fontWeight: FontWeight.w500,
                              ),
                            ),
                          ],
                        ),
                      ),
                      const SizedBox(width: 12),
                      FilledButton(
                        style: FilledButton.styleFrom(
                          backgroundColor: qt.accentOrange,
                          foregroundColor: Colors.white,
                          shape: RoundedRectangleBorder(
                            borderRadius: BorderRadius.circular(8),
                          ),
                        ),
                        onPressed: () => onApproveDraft(d.id),
                        child: const Text('Approve'),
                      ),
                    ],
                  ),
                ),
              ),
          ],
        ],
      ),
    );
  }
}
