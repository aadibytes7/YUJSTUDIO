import 'package:material_ui/material_ui.dart';
import 'package:go_router/go_router.dart';

import '../../../../domain/models/studio_models.dart';
import '../../../core/motion/quiet_motion.dart';
import '../../../core/theme/quiet_tokens.dart';
import '../../overview/view_models/studio_view_model.dart';

class _ModuleFrame extends StatelessWidget {
  const _ModuleFrame({
    required this.indexTag,
    required this.title,
    required this.subtitle,
    this.trailing,
    required this.children,
  });

  final String indexTag;
  final String title;
  final String subtitle;
  final Widget? trailing;
  final List<Widget> children;

  @override
  Widget build(BuildContext context) {
    final qt = QuietTheme.of(context);
    return SingleChildScrollView(
      padding: const EdgeInsets.only(top: 84, bottom: 112),
      child: Center(
        child: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 1220),
          child: Padding(
            padding: const EdgeInsets.symmetric(horizontal: 20),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                QuietScrollReveal(
                  child: Wrap(
                    alignment: WrapAlignment.spaceBetween,
                    crossAxisAlignment: WrapCrossAlignment.end,
                    spacing: 16,
                    runSpacing: 12,
                    children: [
                      Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            '[ $indexTag — WORKSPACE MODULE ]',
                            style: qt.monoStyle.copyWith(color: qt.accentOrange, fontSize: 11),
                          ),
                          const SizedBox(height: 8),
                          Text(title, style: qt.displayStyle.copyWith(fontSize: 34)),
                          const SizedBox(height: 6),
                          Text(subtitle, style: qt.bodyStyle.copyWith(fontSize: 14)),
                        ],
                      ),
                      ?trailing,
                    ],
                  ),
                ),
                const SizedBox(height: 22),
                ...children,
              ],
            ),
          ),
        ),
      ),
    );
  }
}

/// 02 — Campaigns
class CampaignsView extends StatefulWidget {
  const CampaignsView({super.key, required this.viewModel});
  final StudioViewModel viewModel;

  @override
  State<CampaignsView> createState() => _CampaignsViewState();
}

class _CampaignsViewState extends State<CampaignsView> {
  String _statusFilter = 'all';

  @override
  Widget build(BuildContext context) {
    final qt = QuietTheme.of(context);
    return ListenableBuilder(
      listenable: widget.viewModel,
      builder: (context, _) {
        final items = widget.viewModel.snapshot.campaigns.where((c) {
          return _statusFilter == 'all' || c.status == _statusFilter;
        }).toList();

        return _ModuleFrame(
          indexTag: '02',
          title: 'CAMPAIGNS.',
          subtitle: 'Manage strategic initiatives, brand objectives, and live lifecycle states.',
          trailing: FilledButton.icon(
            style: FilledButton.styleFrom(backgroundColor: qt.accentOrange),
            onPressed: () {
              widget.viewModel.createCampaign(
                name: 'Editorial Sprint #${widget.viewModel.snapshot.campaigns.length + 1}',
                brand: 'yuj-foundation',
                objective: 'awareness',
              );
            },
            icon: const Icon(Icons.add_rounded, size: 18),
            label: const Text('Quick Launch'),
          ),
          children: [
            Wrap(
              spacing: 8,
              runSpacing: 8,
              children: [
                for (final st in const ['all', 'active', 'paused'])
                  ChoiceChip(
                    label: Text(st.toUpperCase()),
                    selected: _statusFilter == st,
                    onSelected: (_) => setState(() => _statusFilter = st),
                  ),
              ],
            ),
            const SizedBox(height: 16),
            for (var i = 0; i < items.length; i++)
              Padding(
                padding: const EdgeInsets.only(bottom: 12),
                child: QuietScrollReveal(
                  delay: Duration(milliseconds: 40 * i),
                  child: QuietHoverSurface(
                    child: Row(
                      children: [
                        Expanded(
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Text(
                                '${items[i].brand.toUpperCase()} · ${items[i].objective.toUpperCase()}',
                                style: qt.monoStyle.copyWith(color: qt.accentOrange, fontSize: 10.5),
                              ),
                              const SizedBox(height: 4),
                              Text(items[i].name, style: qt.headingStyle.copyWith(fontSize: 17)),
                            ],
                          ),
                        ),
                        const SizedBox(width: 12),
                        Container(
                          padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
                          decoration: BoxDecoration(
                            color: (items[i].status == 'active' ? qt.accentCyan : qt.inkDim)
                                .withValues(alpha: 0.14),
                            borderRadius: BorderRadius.circular(999),
                          ),
                          child: Text(
                            items[i].status.toUpperCase(),
                            style: qt.monoStyle.copyWith(
                              fontSize: 10.5,
                              color: items[i].status == 'active' ? qt.accentCyan : qt.inkMuted,
                            ),
                          ),
                        ),
                        const SizedBox(width: 10),
                        OutlinedButton(
                          onPressed: () => widget.viewModel.toggleCampaignStatus(items[i].id),
                          child: Text(items[i].status == 'active' ? 'Pause' : 'Activate'),
                        ),
                      ],
                    ),
                  ),
                ),
              ),
          ],
        );
      },
    );
  }
}

/// 03 — Content Planner
class PlannerView extends StatelessWidget {
  const PlannerView({super.key, required this.viewModel});
  final StudioViewModel viewModel;

  @override
  Widget build(BuildContext context) {
    final qt = QuietTheme.of(context);
    return ListenableBuilder(
      listenable: viewModel,
      builder: (context, _) {
        final plans = viewModel.snapshot.plans;
        return _ModuleFrame(
          indexTag: '03',
          title: 'CONTENT PLANNER.',
          subtitle: 'Weekly editorial slots ready for 1-click handoff to Creative Lab.',
          children: [
            if (plans.isEmpty)
              QuietHoverSurface(
                child: Text(
                  'No editorial plans generated yet.',
                  style: qt.bodyStyle,
                ),
              )
            else
              for (final plan in plans)
                QuietHoverSurface(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        plan.brand.toUpperCase(),
                        style: qt.monoStyle.copyWith(color: qt.accentOrange, fontSize: 11),
                      ),
                      const SizedBox(height: 6),
                      Text(plan.title, style: qt.headingStyle.copyWith(fontSize: 20)),
                      const SizedBox(height: 14),
                      for (final slot in plan.slots)
                        Padding(
                          padding: const EdgeInsets.only(bottom: 10),
                          child: Container(
                            padding: const EdgeInsets.all(14),
                            decoration: BoxDecoration(
                              color: qt.surfaceElevated,
                              borderRadius: BorderRadius.circular(12),
                              border: Border.all(color: qt.line),
                            ),
                            child: Row(
                              children: [
                                SizedBox(
                                  width: 44,
                                  child: Text(
                                    slot.dayLabel.toUpperCase(),
                                    style: qt.monoStyle.copyWith(color: qt.accentCyan, fontSize: 11),
                                  ),
                                ),
                                Expanded(
                                  child: Text(
                                    slot.topic,
                                    style: qt.bodyStyle.copyWith(color: qt.ink),
                                  ),
                                ),
                                OutlinedButton(
                                  onPressed: () {
                                    viewModel.pushToast('Slot loaded into Creative Lab');
                                    context.go(AppDestination.creative.path);
                                  },
                                  child: const Text('Send to Lab →'),
                                ),
                              ],
                            ),
                          ),
                        ),
                    ],
                  ),
                ),
          ],
        );
      },
    );
  }
}

/// 04 — Creative Lab (Engine15)
class CreativeLabView extends StatefulWidget {
  const CreativeLabView({super.key, required this.viewModel});
  final StudioViewModel viewModel;

  @override
  State<CreativeLabView> createState() => _CreativeLabViewState();
}

class _CreativeLabViewState extends State<CreativeLabView> {
  final _captionCtrl = TextEditingController(
    text: 'Every everyday observation builds durable curiosity. Verified facts first.',
  );
  String _platform = 'instagram';
  String _format = 'Portrait 1080×1350';

  @override
  void dispose() {
    _captionCtrl.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final qt = QuietTheme.of(context);
    return _ModuleFrame(
      indexTag: '04',
      title: 'CREATIVE LAB.',
      subtitle: 'Engine15 deterministic renderer · verified-facts composition with zero hallucinated claims.',
      children: [
        QuietHoverSurface(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text('COMPOSER BRIEF', style: qt.monoStyle.copyWith(color: qt.accentOrange, fontSize: 11)),
              const SizedBox(height: 12),
              Wrap(
                spacing: 12,
                runSpacing: 12,
                children: [
                  SizedBox(
                    width: 220,
                    child: DropdownButtonFormField<String>(
                      initialValue: _platform,
                      decoration: const InputDecoration(
                        labelText: 'Channel',
                        border: OutlineInputBorder(),
                      ),
                      items: const [
                        DropdownMenuItem(value: 'instagram', child: Text('Instagram')),
                        DropdownMenuItem(value: 'facebook', child: Text('Facebook')),
                        DropdownMenuItem(value: 'linkedin', child: Text('LinkedIn')),
                      ],
                      onChanged: (v) {
                        if (v != null) setState(() => _platform = v);
                      },
                    ),
                  ),
                  SizedBox(
                    width: 240,
                    child: DropdownButtonFormField<String>(
                      initialValue: _format,
                      decoration: const InputDecoration(
                        labelText: 'Canvas Format',
                        border: OutlineInputBorder(),
                      ),
                      items: const [
                        DropdownMenuItem(value: 'Portrait 1080×1350', child: Text('Portrait 1080×1350')),
                        DropdownMenuItem(value: 'Square 1080×1080', child: Text('Square 1080×1080')),
                        DropdownMenuItem(value: 'Landscape 1200×1080', child: Text('Landscape 1200×1080')),
                      ],
                      onChanged: (v) {
                        if (v != null) setState(() => _format = v);
                      },
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 14),
              TextField(
                controller: _captionCtrl,
                maxLines: 3,
                decoration: const InputDecoration(
                  labelText: 'Verified Copy / Caption',
                  border: OutlineInputBorder(),
                ),
              ),
              const SizedBox(height: 16),
              FilledButton.icon(
                style: FilledButton.styleFrom(backgroundColor: qt.accentOrange),
                onPressed: () {
                  widget.viewModel.createDraftFromLab(
                    brand: 'yuj-foundation',
                    platform: _platform,
                    caption: _captionCtrl.text,
                    format: _format,
                  );
                },
                icon: const Icon(Icons.auto_awesome_rounded, size: 18),
                label: const Text('Synthesize Draft → Review Queue'),
              ),
            ],
          ),
        ),
      ],
    );
  }
}

/// 05 — Review Queue (Human Approval Gate)
class ReviewsView extends StatefulWidget {
  const ReviewsView({super.key, required this.viewModel});
  final StudioViewModel viewModel;

  @override
  State<ReviewsView> createState() => _ReviewsViewState();
}

class _ReviewsViewState extends State<ReviewsView> {
  String _tab = 'draft';

  @override
  Widget build(BuildContext context) {
    final qt = QuietTheme.of(context);
    return ListenableBuilder(
      listenable: widget.viewModel,
      builder: (context, _) {
        final items = widget.viewModel.snapshot.content.where((c) {
          if (_tab == 'all') return true;
          return c.status == _tab;
        }).toList();

        return _ModuleFrame(
          indexTag: '05',
          title: 'REVIEW QUEUE.',
          subtitle: 'Strict human-in-the-loop gate: nothing publishes without explicit approval.',
          children: [
            Wrap(
              spacing: 8,
              runSpacing: 8,
              children: [
                for (final entry in const [
                  ('draft', 'WAITING APPROVAL'),
                  ('approved', 'APPROVED'),
                  ('all', 'ALL CREATIVES'),
                ])
                  ChoiceChip(
                    label: Text(entry.$2),
                    selected: _tab == entry.$1,
                    onSelected: (_) => setState(() => _tab = entry.$1),
                  ),
              ],
            ),
            const SizedBox(height: 16),
            if (items.isEmpty)
              QuietHoverSurface(
                child: Text('No items in this review state.', style: qt.bodyStyle),
              )
            else
              for (final item in items)
                Padding(
                  padding: const EdgeInsets.only(bottom: 12),
                  child: QuietHoverSurface(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Row(
                          mainAxisAlignment: MainAxisAlignment.spaceBetween,
                          children: [
                            Text(
                              '${item.platform.toUpperCase()} · ${item.format}',
                              style: qt.monoStyle.copyWith(color: qt.accentOrange, fontSize: 11),
                            ),
                            Text(
                              item.status.toUpperCase(),
                              style: qt.monoStyle.copyWith(
                                color: item.status == 'approved' ? qt.accentMint : qt.accentAmber,
                                fontSize: 11,
                              ),
                            ),
                          ],
                        ),
                        const SizedBox(height: 8),
                        Text(item.caption, style: qt.bodyStyle.copyWith(color: qt.ink, fontSize: 15)),
                        const SizedBox(height: 12),
                        Wrap(
                          spacing: 10,
                          runSpacing: 8,
                          children: [
                            if (item.status == 'draft' || item.status == 'changes_requested')
                              FilledButton(
                                style: FilledButton.styleFrom(backgroundColor: qt.accentOrange),
                                onPressed: () => widget.viewModel.approveContent(item.id),
                                child: const Text('Approve'),
                              ),
                            if (item.status == 'draft')
                              OutlinedButton(
                                onPressed: () => widget.viewModel.requestContentChanges(item.id),
                                child: const Text('Request Changes'),
                              ),
                            if (item.status == 'approved')
                              OutlinedButton(
                                onPressed: () => widget.viewModel.scheduleApprovedContent(item.id),
                                child: const Text('Schedule on Calendar'),
                              ),
                          ],
                        ),
                      ],
                    ),
                  ),
                ),
          ],
        );
      },
    );
  }
}

/// 06 — Publishing Calendar
class CalendarView extends StatelessWidget {
  const CalendarView({super.key, required this.viewModel});
  final StudioViewModel viewModel;

  @override
  Widget build(BuildContext context) {
    final qt = QuietTheme.of(context);
    return ListenableBuilder(
      listenable: viewModel,
      builder: (context, _) {
        final jobs = viewModel.snapshot.jobs;
        return _ModuleFrame(
          indexTag: '06',
          title: 'PUBLISHING CALENDAR.',
          subtitle: 'Queued and published dispatches across connected brand channels.',
          children: [
            for (final job in jobs)
              Padding(
                padding: const EdgeInsets.only(bottom: 10),
                child: QuietHoverSurface(
                  child: Row(
                    children: [
                      Container(
                        width: 10,
                        height: 10,
                        decoration: BoxDecoration(
                          shape: BoxShape.circle,
                          color: job.status == 'published'
                              ? qt.accentMint
                              : job.status == 'failed'
                                  ? qt.accentAmber
                                  : qt.accentCyan,
                        ),
                      ),
                      const SizedBox(width: 14),
                      Expanded(
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(
                              '${job.platform.toUpperCase()} · ${job.id}',
                              style: qt.headingStyle.copyWith(fontSize: 15),
                            ),
                            Text(
                              job.scheduledAt?.toLocal().toString().substring(0, 16) ?? 'Unscheduled',
                              style: qt.monoStyle.copyWith(fontSize: 11),
                            ),
                          ],
                        ),
                      ),
                      Text(
                        job.status.toUpperCase(),
                        style: qt.monoStyle.copyWith(color: qt.accentOrange, fontSize: 11),
                      ),
                    ],
                  ),
                ),
              ),
          ],
        );
      },
    );
  }
}

/// 07 — AI Intelligence Hub
class IntelligenceView extends StatelessWidget {
  const IntelligenceView({super.key, required this.viewModel});
  final StudioViewModel viewModel;

  @override
  Widget build(BuildContext context) {
    final qt = QuietTheme.of(context);
    return ListenableBuilder(
      listenable: viewModel,
      builder: (context, _) {
        final strategies = viewModel.snapshot.strategies;
        return _ModuleFrame(
          indexTag: '07',
          title: 'AI INTELLIGENCE.',
          subtitle: 'Brand strategy angles and evidence-backed recommendations.',
          children: [
            for (final st in strategies)
              Padding(
                padding: const EdgeInsets.only(bottom: 12),
                child: QuietHoverSurface(
                  child: Row(
                    children: [
                      Expanded(
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(
                              st.brand.toUpperCase(),
                              style: qt.monoStyle.copyWith(color: qt.accentCyan, fontSize: 11),
                            ),
                            const SizedBox(height: 4),
                            Text(st.title, style: qt.headingStyle.copyWith(fontSize: 17)),
                            const SizedBox(height: 4),
                            Text(st.angle, style: qt.bodyStyle.copyWith(fontSize: 13.5)),
                          ],
                        ),
                      ),
                      const SizedBox(width: 12),
                      if (st.status != 'active')
                        FilledButton(
                          style: FilledButton.styleFrom(backgroundColor: qt.accentOrange),
                          onPressed: () => viewModel.approveStrategy(st.id),
                          child: const Text('Activate'),
                        )
                      else
                        Text(
                          'ACTIVE',
                          style: qt.monoStyle.copyWith(color: qt.accentMint, fontSize: 11),
                        ),
                    ],
                  ),
                ),
              ),
          ],
        );
      },
    );
  }
}

/// 08 — Performance Analytics
class AnalyticsView extends StatelessWidget {
  const AnalyticsView({super.key, required this.viewModel});
  final StudioViewModel viewModel;

  @override
  Widget build(BuildContext context) {
    final qt = QuietTheme.of(context);
    return ListenableBuilder(
      listenable: viewModel,
      builder: (context, _) {
        final ins = viewModel.snapshot.insights;
        return _ModuleFrame(
          indexTag: '08',
          title: 'PERFORMANCE.',
          subtitle: 'Observed on ${ins.postsWithInsights} of ${ins.publishedPosts} published posts · missing metrics stay —.',
          children: [
            Wrap(
              spacing: 14,
              runSpacing: 14,
              children: [
                _StatCard(label: 'OBSERVED REACH', value: '${ins.totalReach}'),
                _StatCard(label: 'OBSERVED VIEWS', value: '${ins.totalViews}'),
                _StatCard(
                  label: 'COVERAGE',
                  value: '${ins.postsWithInsights}/${ins.publishedPosts}',
                ),
              ],
            ),
            const SizedBox(height: 18),
            for (final pb in ins.platformBreakdown)
              Padding(
                padding: const EdgeInsets.only(bottom: 10),
                child: QuietHoverSurface(
                  child: Row(
                    children: [
                      Expanded(
                        child: Text(
                          pb.platform.toUpperCase(),
                          style: qt.headingStyle.copyWith(fontSize: 15),
                        ),
                      ),
                      Text(
                        '${pb.posts} posts · ${pb.reach} reach · ${pb.engagementRate.toStringAsFixed(1)}% eng',
                        style: qt.monoStyle.copyWith(fontSize: 12, color: qt.ink),
                      ),
                    ],
                  ),
                ),
              ),
          ],
        );
      },
    );
  }
}

class _StatCard extends StatelessWidget {
  const _StatCard({required this.label, required this.value});
  final String label;
  final String value;

  @override
  Widget build(BuildContext context) {
    final qt = QuietTheme.of(context);
    return SizedBox(
      width: 240,
      child: QuietHoverSurface(
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(label, style: qt.monoStyle.copyWith(color: qt.accentOrange, fontSize: 11)),
            const SizedBox(height: 6),
            Text(value, style: qt.headingStyle.copyWith(fontSize: 28)),
          ],
        ),
      ),
    );
  }
}

/// 09 — Pipeline Health & Operations
class OperationsView extends StatelessWidget {
  const OperationsView({super.key, required this.viewModel});
  final StudioViewModel viewModel;

  @override
  Widget build(BuildContext context) {
    final qt = QuietTheme.of(context);
    return ListenableBuilder(
      listenable: viewModel,
      builder: (context, _) {
        final s = viewModel.snapshot;
        final failed = s.jobs.where((j) => j.status == 'failed').length;
        return _ModuleFrame(
          indexTag: '09',
          title: 'PIPELINE HEALTH.',
          subtitle: 'Service boundary telemetry across Gateway, Engine15 Renderer, Scheduler, and Publishers.',
          children: [
            QuietHoverSurface(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    'RUNTIME BOUNDARIES',
                    style: qt.monoStyle.copyWith(color: qt.accentCyan, fontSize: 11),
                  ),
                  const SizedBox(height: 12),
                  Text(
                    'Mode: ${s.mode.name.toUpperCase()} · Production Jobs: ${s.production.length} · Failed Publish Jobs: $failed',
                    style: qt.bodyStyle.copyWith(color: qt.ink, fontSize: 14),
                  ),
                ],
              ),
            ),
          ],
        );
      },
    );
  }
}

/// 10 — Connections & Settings
class SettingsView extends StatelessWidget {
  const SettingsView({super.key, required this.viewModel});
  final StudioViewModel viewModel;

  @override
  Widget build(BuildContext context) {
    final qt = QuietTheme.of(context);
    return ListenableBuilder(
      listenable: viewModel,
      builder: (context, _) {
        final s = viewModel.snapshot;
        return _ModuleFrame(
          indexTag: '10',
          title: 'CONNECTIONS.',
          subtitle:
              'Backend: ${viewModel.backendReachable ? 'CONNECTED' : 'OFFLINE PREVIEW'} · Mode: ${s.mode.name.toUpperCase()}',
          trailing: Wrap(
            spacing: 10,
            runSpacing: 8,
            children: [
              if (viewModel.needsLogin)
                FilledButton.icon(
                  style: FilledButton.styleFrom(backgroundColor: qt.accentCyan, foregroundColor: Colors.black),
                  onPressed: () => _openSignInDialog(context),
                  icon: const Icon(Icons.lock_open_rounded, size: 16),
                  label: const Text('Sign In to Live Backend'),
                ),
              OutlinedButton.icon(
                onPressed: viewModel.toggleTheme,
                icon: const Icon(Icons.contrast_rounded, size: 16),
                label: Text(qt.isDark ? 'Switch to Warm Paper' : 'Switch to Dark Charcoal'),
              ),
              if (s.mode == StudioMode.demo)
                FilledButton(
                  style: FilledButton.styleFrom(backgroundColor: qt.accentOrange),
                  onPressed: viewModel.resetDemoData,
                  child: const Text('Reset Demo Workspace'),
                ),
            ],
          ),
          children: [
            for (final acc in s.accounts)
              Padding(
                padding: const EdgeInsets.only(bottom: 10),
                child: QuietHoverSurface(
                  child: Row(
                    children: [
                      Expanded(
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(
                              '${acc.platform.toUpperCase()} · ${acc.brand}',
                              style: qt.monoStyle.copyWith(color: qt.accentOrange, fontSize: 10.5),
                            ),
                            const SizedBox(height: 4),
                            Text(acc.handle, style: qt.headingStyle.copyWith(fontSize: 16)),
                          ],
                        ),
                      ),
                      Text(
                        acc.ready ? 'READY' : 'PENDING',
                        style: qt.monoStyle.copyWith(
                          color: acc.ready ? qt.accentMint : qt.accentAmber,
                          fontSize: 11,
                        ),
                      ),
                    ],
                  ),
                ),
              ),
          ],
        );
      },
    );
  }

  Future<void> _openSignInDialog(BuildContext context) async {
    final emailCtrl = TextEditingController();
    final passCtrl = TextEditingController();
    final qt = QuietTheme.of(context);
    await showDialog<void>(
      context: context,
      builder: (ctx) => AlertDialog(
        backgroundColor: qt.surface,
        title: Text('Live Workspace Sign-In', style: qt.headingStyle),
        content: SizedBox(
          width: 360,
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              TextField(
                controller: emailCtrl,
                decoration: const InputDecoration(
                  labelText: 'Email (leave blank for operator password)',
                  border: OutlineInputBorder(),
                ),
              ),
              const SizedBox(height: 12),
              TextField(
                controller: passCtrl,
                obscureText: true,
                decoration: const InputDecoration(
                  labelText: 'Password',
                  border: OutlineInputBorder(),
                ),
              ),
            ],
          ),
        ),
        actions: [
          TextButton(onPressed: () => Navigator.of(ctx).pop(), child: const Text('Cancel')),
          FilledButton(
            style: FilledButton.styleFrom(backgroundColor: qt.accentOrange),
            onPressed: () async {
              final ok = await viewModel.signIn(
                email: emailCtrl.text,
                password: passCtrl.text,
              );
              if (ok && ctx.mounted) Navigator.of(ctx).pop();
            },
            child: const Text('Sign In'),
          ),
        ],
      ),
    );
    emailCtrl.dispose();
    passCtrl.dispose();
  }
}
