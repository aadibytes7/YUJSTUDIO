import 'package:material_ui/material_ui.dart';

import '../../domain/models/studio_models.dart';
import '../services/yuj_api_service.dart';

@immutable
class FlowWindow {
  const FlowWindow({
    required this.current7d,
    required this.previous7d,
    required this.buckets,
  });

  final int current7d;
  final int previous7d;
  final List<double> buckets;
}

@immutable
class BestWindowResult {
  const BestWindowResult({
    required this.enough,
    required this.have,
    this.label = '',
    this.matchedCount = 0,
    this.totalCount = 0,
    this.avgEngagementPct = '0.0',
  });

  final bool enough;
  final int have;
  final String label;
  final int matchedCount;
  final int totalCount;
  final String avgEngagementPct;
}

class StudioSessionState {
  const StudioSessionState({
    required this.backendReachable,
    required this.isLive,
    required this.needsLogin,
    this.userName = 'Workspace Admin',
    this.workspaceName = 'YUJ Ecosystem',
    this.platformCapabilities = const {},
  });

  final bool backendReachable;
  final bool isLive;
  final bool needsLogin;
  final String userName;
  final String workspaceName;
  final Map<String, bool> platformCapabilities;
}

class StudioLoadResult {
  const StudioLoadResult({
    required this.snapshot,
    this.backendReachable = false,
    this.needsLogin = false,
  });

  final StudioSnapshot snapshot;
  final bool backendReachable;
  final bool needsLogin;
}

class StudioRepository {
  StudioRepository({required this.api});

  final YujApiService api;

  Future<StudioSessionState> fetchSessionState() async {
    try {
      final cfg = await api.getJson(
        '/api/config',
        timeout: const Duration(seconds: 6),
      );
      final caps = _parseCaps(cfg['platform_capabilities']);
      final isLive = cfg['mode'] == 'live';
      if (!isLive) {
        return StudioSessionState(
          backendReachable: true,
          isLive: false,
          needsLogin: false,
          platformCapabilities: caps,
        );
      }

      final ses = await api.getJson(
        '/api/session',
        timeout: const Duration(seconds: 6),
      );
      if (ses['authenticated'] != true) {
        return StudioSessionState(
          backendReachable: true,
          isLive: true,
          needsLogin: true,
          platformCapabilities: caps,
        );
      }
      api.csrfToken = (ses['csrf'] ?? '').toString();
      return StudioSessionState(
        backendReachable: true,
        isLive: true,
        needsLogin: false,
        userName: (ses['user'] ?? 'Workspace Admin').toString(),
        workspaceName: (ses['workspace_name'] ?? 'YUJ Ecosystem').toString(),
        platformCapabilities: caps,
      );
    } catch (_) {
      return const StudioSessionState(
        backendReachable: false,
        isLive: false,
        needsLogin: false,
      );
    }
  }

  Future<List<AccountModel>> fetchAccounts() async {
    final json = await api.getJson('/api/social/v1/accounts');
    return _listOf(json, 'accounts').map(AccountModel.fromJson).toList();
  }

  Future<List<CampaignModel>> fetchCampaigns() async {
    final json = await api.getJson('/api/social/v1/campaigns?limit=200');
    return _listOf(json, 'campaigns').map(CampaignModel.fromJson).toList();
  }

  Future<List<ContentItemModel>> fetchContent() async {
    final json = await api.getJson('/api/social/v1/content?limit=200');
    return _listOf(json, 'content').map(ContentItemModel.fromJson).toList();
  }

  Future<List<PublishJobModel>> fetchJobs() async {
    final json = await api.getJson('/api/social/v1/jobs?limit=250');
    return _listOf(json, 'jobs').map(PublishJobModel.fromJson).toList();
  }

  Future<List<ProductionJobModel>> fetchProductionJobs() async {
    final json = await api.getJson('/api/social/v1/production/jobs?limit=200');
    return _listOf(json, 'production').map(ProductionJobModel.fromJson).toList();
  }

  Future<InsightsSummary> fetchInsights({int periodDays = 30}) async {
    final insJson = await api.getJson('/api/social/v1/analytics/overview?days=$periodDays');
    final series = _listOf(insJson, 'time_series').map(TimeSeriesPoint.fromJson).toList();
    return InsightsSummary(
      periodDays: (insJson['period_days'] as num?)?.toInt() ?? periodDays,
      publishedPosts: (insJson['published_posts'] as num?)?.toInt() ?? 0,
      postsWithInsights: (insJson['posts_with_insights'] as num?)?.toInt() ?? 0,
      timeSeries: series,
      platformBreakdown: _parseBreakdown(_listOf(insJson, 'groups')),
      posts: const [],
    );
  }

  Future<StudioLoadResult> loadWorkspace({int periodDays = 30}) async {
    try {
      final cfg = await api.getJson('/api/config');
      final isLive = cfg['mode'] == 'live';
      if (!isLive) {
        return StudioLoadResult(
          snapshot: buildDemoSnapshot(periodDays: periodDays),
          backendReachable: true,
        );
      }

      final ses = await api.getJson('/api/session');
      if (ses['authenticated'] != true) {
        return StudioLoadResult(
          snapshot: buildDemoSnapshot(periodDays: periodDays),
          backendReachable: true,
          needsLogin: true,
        );
      }
      api.csrfToken = (ses['csrf'] ?? '').toString();

      final results = await Future.wait([
        api.getJson('/api/social/v1/accounts'),
        api.getJson('/api/social/v1/campaigns?limit=200'),
        api.getJson('/api/social/v1/content?limit=200'),
        api.getJson('/api/social/v1/jobs?limit=250'),
        api.getJson('/api/social/v1/production/jobs?limit=200'),
        api.getJson('/api/social/v1/analytics/overview?days=$periodDays'),
      ]);

      final accounts = _listOf(results[0], 'accounts').map(AccountModel.fromJson).toList();
      final campaigns = _listOf(results[1], 'campaigns').map(CampaignModel.fromJson).toList();
      final content = _listOf(results[2], 'content').map(ContentItemModel.fromJson).toList();
      final jobs = _listOf(results[3], 'jobs').map(PublishJobModel.fromJson).toList();
      final production = _listOf(results[4], 'production').map(ProductionJobModel.fromJson).toList();
      final insJson = results[5];
      final series = _listOf(insJson, 'time_series').map(TimeSeriesPoint.fromJson).toList();

      return StudioLoadResult(
        backendReachable: true,
        snapshot: StudioSnapshot(
          mode: StudioMode.live,
          userName: (ses['user'] ?? 'Workspace Admin').toString(),
          workspaceName: (ses['workspace_name'] ?? 'YUJ Ecosystem').toString(),
          accounts: accounts,
          campaigns: campaigns,
          plans: const [],
          content: content,
          jobs: jobs,
          production: production,
          insights: InsightsSummary(
            periodDays: (insJson['period_days'] as num?)?.toInt() ?? periodDays,
            publishedPosts: (insJson['published_posts'] as num?)?.toInt() ?? 0,
            postsWithInsights: (insJson['posts_with_insights'] as num?)?.toInt() ?? 0,
            timeSeries: series,
            platformBreakdown: _parseBreakdown(_listOf(insJson, 'groups')),
            posts: const [],
          ),
          events: const [],
          strategies: const [],
          platformCapabilities: _parseCaps(cfg['platform_capabilities']),
        ),
      );
    } catch (_) {
      return StudioLoadResult(
        snapshot: buildDemoSnapshot(periodDays: periodDays),
        backendReachable: false,
      );
    }
  }

  Future<StudioSnapshot> loadSnapshot({int periodDays = 30}) async {
    return (await loadWorkspace(periodDays: periodDays)).snapshot;
  }

  Future<void> signIn({String email = '', required String password}) async {
    final res = email.trim().isNotEmpty
        ? await api.postJson('/api/auth/login', {'email': email.trim(), 'password': password})
        : await api.postJson('/api/login', {'password': password});
    final csrf = (res['csrf'] ?? '').toString();
    if (csrf.isNotEmpty) {
      api.csrfToken = csrf;
    }
  }

  Future<void> createLiveCampaign({
    required String name,
    required String brand,
    required String objective,
  }) async {
    await api.postJson('/api/social/v1/campaigns', {
      'name': name,
      'brand': brand,
      'objective': objective,
    });
  }

  Future<void> transitionLiveCampaign(String id, String status) async {
    await api.postJson('/api/social/v1/campaigns/$id/transition', {'status': status});
  }

  Future<void> approveLiveContent(String id) async {
    await api.postJson('/api/social/v1/content/$id/approve', {});
  }

  Future<void> requestLiveChanges(String id) async {
    await api.postJson('/api/v1/content/$id/request-changes', {'note': 'Revisions requested'});
  }

  Future<void> scheduleLiveContent(String id, DateTime runAtUtc) async {
    await api.postJson('/api/social/v1/content/$id/schedule', {
      'run_at': runAtUtc.toUtc().toIso8601String(),
    });
  }

  /// Real last-7-day flow counts from item timestamps; returns null when no item has a timestamp.
  static FlowWindow? computeFlow7Days<T>(
    List<T> items,
    DateTime? Function(T item) getTimestamp, {
    DateTime? now,
  }) {
    final clock = now ?? DateTime.now();
    final stamps = items.map(getTimestamp).whereType<DateTime>().toList();
    if (stamps.isEmpty) return null;

    final buckets = List<double>.filled(7, 0);
    var cur = 0;
    var prev = 0;
    const dayMs = Duration.millisecondsPerDay;

    for (final ts in stamps) {
      final ageMs = clock.difference(ts).inMilliseconds;
      if (ageMs >= 0 && ageMs < 7 * dayMs) {
        cur++;
        final idx = 6 - (ageMs ~/ dayMs);
        if (idx >= 0 && idx < 7) {
          buckets[idx] += 1;
        }
      } else if (ageMs >= 7 * dayMs && ageMs < 14 * dayMs) {
        prev++;
      }
    }
    return FlowWindow(current7d: cur, previous7d: prev, buckets: buckets);
  }

  /// Forward-looking 7-day load for scheduled jobs.
  static ({int total, List<double> buckets}) computeAhead7Days(
    List<PublishJobModel> scheduledJobs, {
    DateTime? now,
  }) {
    final clock = now ?? DateTime.now();
    final dayStart = DateTime(clock.year, clock.month, clock.day);
    final buckets = List<double>.filled(7, 0);
    var total = 0;
    for (final job in scheduledJobs) {
      final t = job.scheduledAt;
      if (t == null) continue;
      final idx = t.difference(dayStart).inDays;
      if (idx >= 0 && idx < 7) {
        buckets[idx] += 1;
        total++;
      }
    }
    return (total: total, buckets: buckets);
  }

  /// Best 2-hour posting window from measured posts; withheld until >= 5 measured posts.
  static BestWindowResult computeBestWindow(List<MeasuredPost> posts) {
    final rows = <({int slot, double rate})>[];
    for (final p in posts) {
      final t = p.publishedAt;
      if (t == null) continue;
      final base = p.views > 0 ? p.views : p.reach;
      if (base <= 0) continue;
      rows.add((slot: (t.hour ~/ 2) * 2, rate: p.engagements / base));
    }
    if (rows.length < 5) {
      return BestWindowResult(enough: false, have: rows.length);
    }
    final grouped = <int, ({int n, double sum})>{};
    for (final r in rows) {
      final cur = grouped[r.slot] ?? (n: 0, sum: 0.0);
      grouped[r.slot] = (n: cur.n + 1, sum: cur.sum + r.rate);
    }
    int? bestSlot;
    var bestAvg = -1.0;
    var bestCount = 0;
    grouped.forEach((slot, agg) {
      final avg = agg.sum / agg.n;
      if (agg.n >= 2 && avg > bestAvg) {
        bestAvg = avg;
        bestSlot = slot;
        bestCount = agg.n;
      }
    });
    if (bestSlot == null) {
      return BestWindowResult(enough: false, have: rows.length);
    }
    return BestWindowResult(
      enough: true,
      have: rows.length,
      label: '${_hourLabel(bestSlot!)}–${_hourLabel(bestSlot! + 2)}',
      matchedCount: bestCount,
      totalCount: rows.length,
      avgEngagementPct: (bestAvg * 100).toStringAsFixed(1),
    );
  }

  /// Rule-based, evidence-backed Copilot insights computed locally from workspace state.
  static List<CopilotInsight> buildCopilotInsights(StudioSnapshot s) {
    final out = <CopilotInsight>[];
    final drafts = s.content.where((c) => c.status == 'draft').toList();
    final changes = s.content.where((c) => c.status == 'changes_requested').toList();
    final failedCount = s.jobs.where((j) => const {'failed', 'uncertain', 'dead_letter'}.contains(j.status)).length;
    final scheduledJobs = s.jobs.where((j) => const {'scheduled', 'retry'}.contains(j.status)).toList();
    final activeJobContentIds = s.jobs
        .where((j) => !const {'failed', 'dead_letter', 'cancelled'}.contains(j.status))
        .map((j) => j.contentId)
        .toSet();
    final approvedUnscheduled = s.content.where((c) => c.status == 'approved' && !activeJobContentIds.contains(c.id)).toList();
    final ahead = computeAhead7Days(scheduledJobs);

    if (s.accounts.isEmpty) {
      out.add(const CopilotInsight(
        id: 'connect',
        priority: 95,
        accentHex: Color(0xFFFF5500),
        icon: Icons.link_rounded,
        title: 'Connect a social account to start publishing',
        body: 'Nothing can be scheduled until at least one account is connected and ready.',
        evidence: 'Accounts connected: 0',
        destination: AppDestination.settings,
        cta: 'Open connections',
      ));
    }
    if (failedCount > 0) {
      out.add(CopilotInsight(
        id: 'failed',
        priority: 100,
        accentHex: const Color(0xFFF7C25C),
        icon: Icons.warning_amber_rounded,
        title: '$failedCount post${failedCount == 1 ? '' : 's'} need${failedCount == 1 ? 's' : ''} attention',
        body: 'These publishing jobs failed or ended in an uncertain state. Inspect the pipeline before retrying.',
        evidence: 'Source: publishing jobs',
        destination: AppDestination.operations,
        cta: 'Inspect pipeline',
      ));
    }
    if (drafts.isNotEmpty) {
      out.add(CopilotInsight(
        id: 'drafts',
        priority: 90,
        accentHex: const Color(0xFFFF5500),
        icon: Icons.gavel_rounded,
        title: '${drafts.length} draft${drafts.length == 1 ? ' is' : 's are'} waiting for your approval',
        body: 'Human-in-the-loop gate: nothing publishes until you explicitly approve it.',
        evidence: 'Review queue: ${drafts.length}',
        destination: AppDestination.reviews,
        cta: 'Open review queue',
      ));
    }
    if (changes.isNotEmpty) {
      out.add(CopilotInsight(
        id: 'changes',
        priority: 70,
        accentHex: const Color(0xFFA78BFA),
        icon: Icons.edit_note_rounded,
        title: '${changes.length} piece${changes.length == 1 ? '' : 's'} need${changes.length == 1 ? 's' : ''} revisions',
        body: 'Reviewers asked for copy or visual updates before approval.',
        evidence: 'Status: changes requested',
        destination: AppDestination.reviews,
        cta: 'Review feedback',
      ));
    }
    if (approvedUnscheduled.isNotEmpty) {
      out.add(CopilotInsight(
        id: 'unscheduled',
        priority: 80,
        accentHex: const Color(0xFF00E5C0),
        icon: Icons.calendar_today_rounded,
        title: '${approvedUnscheduled.length} approved post${approvedUnscheduled.length == 1 ? ' has' : 's have'} no publish time',
        body: 'Approved content is ready to schedule on the calendar.',
        evidence: 'Approved, unscheduled: ${approvedUnscheduled.length}',
        destination: AppDestination.calendar,
        cta: 'Schedule posts',
      ));
    }
    if (s.accounts.any((a) => a.ready) &&
        s.jobs.any((j) => j.status == 'published') &&
        ahead.total == 0 &&
        scheduledJobs.isEmpty) {
      out.add(const CopilotInsight(
        id: 'gap',
        priority: 55,
        accentHex: Color(0xFF00E5C0),
        icon: Icons.schedule_rounded,
        title: 'Nothing is scheduled for the next 7 days',
        body: 'Plan the next editorial batch to keep your publishing cadence active.',
        evidence: 'Scheduled in next 7 days: 0',
        destination: AppDestination.planner,
        cta: 'Plan content',
      ));
    }

    final win = computeBestWindow(s.insights.posts);
    if (win.enough) {
      out.add(CopilotInsight(
        id: 'window',
        priority: 50,
        accentHex: const Color(0xFF00E5C0),
        icon: Icons.bolt_rounded,
        title: 'Best engagement window so far: ${win.label}',
        body: 'Posts published in this 2-hour slot earned the highest average engagement rate (past observation, not a guarantee).',
        evidence: '${win.matchedCount} of ${win.totalCount} measured posts · avg ${win.avgEngagementPct}% engagement',
        destination: AppDestination.analytics,
        cta: 'View performance',
      ));
    } else if (s.insights.posts.isNotEmpty) {
      out.add(CopilotInsight(
        id: 'window-wait',
        priority: 15,
        accentHex: const Color(0xFF91A0B5),
        icon: Icons.schedule_rounded,
        title: 'Timing insights need more measured posts',
        body: 'Posting-time patterns unlock once at least 5 published posts report reach and engagement.',
        evidence: 'Measured posts: ${win.have} of 5',
        destination: AppDestination.analytics,
        cta: 'View performance',
      ));
    }

    final plats = s.insights.platformBreakdown.where((p) => p.reach > 0).toList()
      ..sort((a, b) => b.reach.compareTo(a.reach));
    if (plats.length >= 2) {
      final top = plats.first;
      out.add(CopilotInsight(
        id: 'platform',
        priority: 40,
        accentHex: const Color(0xFFA78BFA),
        icon: Icons.bar_chart_rounded,
        title: '${_platformLabel(top.platform)} drives ${top.percentage}% of observed reach',
        body: 'Share of reach across measured posts in the selected ${s.insights.periodDays}-day period.',
        evidence: '${top.posts} post${top.posts == 1 ? '' : 's'} · ${top.reach} reach',
        destination: AppDestination.analytics,
        cta: 'Compare platforms',
      ));
    }

    out.sort((a, b) => b.priority.compareTo(a.priority));
    return out;
  }

  /// Empty live-mode baseline before real API responses arrive.
  static StudioSnapshot buildEmptySnapshot({
    StudioMode mode = StudioMode.live,
    int periodDays = 30,
    String userName = 'Workspace Admin',
    String workspaceName = 'YUJ Ecosystem',
    Map<String, bool> platformCapabilities = const {},
  }) {
    return StudioSnapshot(
      mode: mode,
      userName: userName,
      workspaceName: workspaceName,
      accounts: const [],
      campaigns: const [],
      plans: const [],
      content: const [],
      jobs: const [],
      production: const [],
      insights: InsightsSummary(
        periodDays: periodDays,
        publishedPosts: 0,
        postsWithInsights: 0,
        timeSeries: const [],
        platformBreakdown: const [],
        posts: const [],
      ),
      events: const [],
      strategies: const [],
      platformCapabilities: platformCapabilities,
    );
  }

  /// Offline seeded Demo Mode mirroring the exact YUJ Studio domain model.
  static StudioSnapshot buildDemoSnapshot({int periodDays = 30}) {
    final now = DateTime.now();
    DateTime ago(int days, [int hour = 10]) => now.subtract(Duration(days: days)).copyWith(hour: hour, minute: 0);
    DateTime ahead(int days, [int hour = 11]) => now.add(Duration(days: days)).copyWith(hour: hour, minute: 0);

    return StudioSnapshot(
      mode: StudioMode.demo,
      userName: 'Workspace Admin',
      workspaceName: 'YUJ Ecosystem',
      accounts: const [
        AccountModel(id: 'ig-1', brand: 'yuj-foundation', platform: 'instagram', handle: '@yujfoundation', ready: true),
        AccountModel(id: 'ig-2', brand: 'yuj-greenbuild', platform: 'instagram', handle: '@yujgreenbuild', ready: true),
        AccountModel(id: 'ig-3', brand: 'yuj-world', platform: 'instagram', handle: '@yujworld', ready: true),
        AccountModel(id: 'fb-1', brand: 'yuj-foundation', platform: 'facebook', handle: 'YUJ Foundation', ready: true),
        AccountModel(id: 'fb-2', brand: 'yuj-greenbuild', platform: 'facebook', handle: 'YUJ GreenBuild', ready: true),
        AccountModel(id: 'li-1', brand: 'yuj-world', platform: 'linkedin', handle: 'YUJ World', ready: true),
        AccountModel(id: 'li-2', brand: 'yuj-greenbuild', platform: 'linkedin', handle: 'GreenBuild India', ready: true),
      ],
      campaigns: [
        CampaignModel(
          id: 'life-education-spring',
          name: 'Life Education · Everyday Growth',
          brand: 'yuj-foundation',
          objective: 'community',
          status: 'active',
          createdAt: ago(2),
        ),
        CampaignModel(
          id: 'crack-filler-stories',
          name: 'YUJ Crack Filler · Product Stories',
          brand: 'yuj-greenbuild',
          objective: 'consideration',
          status: 'active',
          createdAt: ago(9),
        ),
        CampaignModel(
          id: 'community-commerce',
          name: 'Community Commerce · Retail Connect',
          brand: 'yuj-world',
          objective: 'awareness',
          status: 'paused',
          createdAt: ago(16),
        ),
      ],
      plans: const [
        PlanModel(
          id: 'plan-wk1',
          brand: 'yuj-foundation',
          title: 'Week 48 · Everyday Curiosity Loop',
          slots: [
            PlanSlotModel(id: 'slot-1', dayLabel: 'Mon', topic: 'Why curiosity beats memorization', platform: 'instagram', state: 'proposed'),
            PlanSlotModel(id: 'slot-2', dayLabel: 'Wed', topic: '3 checks before exterior wall repair', platform: 'facebook', state: 'proposed'),
            PlanSlotModel(id: 'slot-3', dayLabel: 'Fri', topic: 'Field accountability in local retail', platform: 'linkedin', state: 'in_creative'),
          ],
        ),
      ],
      content: [
        ContentItemModel(
          id: 'cnt-1',
          brand: 'yuj-foundation',
          campaignId: 'life-education-spring',
          platform: 'instagram',
          caption: 'Education is not limited to classrooms. Every everyday interaction is a chance to cultivate curiosity.',
          status: 'draft',
          format: 'Portrait 1080×1350',
          qualityScore: 92,
          createdAt: ago(1),
        ),
        ContentItemModel(
          id: 'cnt-2',
          brand: 'yuj-greenbuild',
          campaignId: 'crack-filler-stories',
          platform: 'facebook',
          caption: 'YUJ Crack Filler — 3 critical questions every homeowner should ask before starting exterior wall repairs.',
          status: 'draft',
          format: 'Square 1080×1080',
          qualityScore: 89,
          createdAt: ago(3),
        ),
        ContentItemModel(
          id: 'cnt-3',
          brand: 'yuj-world',
          campaignId: 'community-commerce',
          platform: 'linkedin',
          caption: 'Resilient local supply chains rely on measurable craftsmanship and transparent field telemetry.',
          status: 'approved',
          format: 'Landscape 1200×1080',
          qualityScore: 94,
          createdAt: ago(5),
        ),
        ContentItemModel(
          id: 'cnt-4',
          brand: 'yuj-foundation',
          campaignId: 'life-education-spring',
          platform: 'instagram',
          caption: 'How micro-observations at home turn routine chores into creative problem-solving sessions.',
          status: 'published',
          format: 'Portrait 1080×1350',
          qualityScore: 95,
          createdAt: ago(8),
        ),
      ],
      jobs: [
        PublishJobModel(id: 'job-1', contentId: 'cnt-3', platform: 'linkedin', status: 'scheduled', scheduledAt: ahead(1, 10)),
        PublishJobModel(id: 'job-2', contentId: 'cnt-3', platform: 'instagram', status: 'scheduled', scheduledAt: ahead(2, 11)),
        PublishJobModel(id: 'job-3', contentId: 'cnt-1', platform: 'instagram', status: 'scheduled', scheduledAt: ahead(3, 10)),
        PublishJobModel(id: 'job-4', contentId: 'cnt-2', platform: 'facebook', status: 'scheduled', scheduledAt: ahead(5, 16)),
        PublishJobModel(id: 'job-5', contentId: 'cnt-4', platform: 'instagram', status: 'scheduled', scheduledAt: ahead(9, 10)),
        PublishJobModel(id: 'job-6', contentId: 'cnt-4', platform: 'instagram', status: 'published', scheduledAt: ago(4, 11), remotePostId: 'META-IG-20261027-04'),
        PublishJobModel(id: 'job-7', contentId: 'cnt-2', platform: 'facebook', status: 'failed', scheduledAt: ago(2, 14)),
      ],
      production: [
        ProductionJobModel(id: 'prod-1', status: 'imported', templateName: 'Engine15 Editorial Card', createdAt: ago(1)),
        ProductionJobModel(id: 'prod-2', status: 'imported', templateName: 'Engine15 Product Spec', createdAt: ago(8)),
      ],
      insights: InsightsSummary(
        periodDays: periodDays,
        publishedPosts: 5,
        postsWithInsights: 5,
        timeSeries: const [
          TimeSeriesPoint(date: 'Oct 17', reach: 4120, views: 5600, likes: 310, comments: 42, saved: 98, shares: 64),
          TimeSeriesPoint(date: 'Oct 21', reach: 3250, views: 3980, likes: 185, comments: 19, saved: 44, shares: 28),
          TimeSeriesPoint(date: 'Oct 24', reach: 2890, views: 3420, likes: 245, comments: 36, saved: 52, shares: 39),
          TimeSeriesPoint(date: 'Oct 27', reach: 3580, views: 4210, likes: 210, comments: 24, saved: 68, shares: 45),
          TimeSeriesPoint(date: 'Oct 29', reach: 2410, views: 2900, likes: 142, comments: 16, saved: 31, shares: 22),
        ],
        platformBreakdown: const [
          PlatformBreakdown(platform: 'instagram', posts: 2, reach: 7700, views: 9810, engagementRate: 11.2, percentage: 47),
          PlatformBreakdown(platform: 'facebook', posts: 2, reach: 5660, views: 6880, engagementRate: 8.6, percentage: 35),
          PlatformBreakdown(platform: 'linkedin', posts: 1, reach: 2890, views: 3420, engagementRate: 12.9, percentage: 18),
        ],
        posts: [
          MeasuredPost(id: 'post-1', title: 'Everyday curiosity', platform: 'instagram', publishedAt: ago(14, 10), reach: 4120, views: 5600, engagements: 514),
          MeasuredPost(id: 'post-2', title: 'Wall repair checks', platform: 'facebook', publishedAt: ago(10, 15), reach: 3250, views: 3980, engagements: 276),
          MeasuredPost(id: 'post-3', title: 'Community accountability', platform: 'linkedin', publishedAt: ago(7, 11), reach: 2890, views: 3420, engagements: 372),
          MeasuredPost(id: 'post-4', title: 'Problem solving at home', platform: 'instagram', publishedAt: ago(4, 11), reach: 3580, views: 4210, engagements: 347),
          MeasuredPost(id: 'post-5', title: 'Field note digest', platform: 'facebook', publishedAt: ago(2, 10), reach: 2410, views: 2900, engagements: 211),
        ],
      ),
      events: [
        ActivityEvent(action: 'creative draft generated', timestamp: now.subtract(const Duration(hours: 3))),
        ActivityEvent(action: 'campaign telemetry synced', timestamp: now.subtract(const Duration(days: 1))),
        ActivityEvent(action: 'workspace initialized', timestamp: now.subtract(const Duration(days: 5))),
      ],
      strategies: const [
        StrategyCardModel(
          id: 'strat-1',
          brand: 'yuj-foundation',
          title: 'Everyday Curiosity Loop',
          angle: 'Short micro-prompts linking home observations to structured curiosity.',
          status: 'active',
        ),
        StrategyCardModel(
          id: 'strat-2',
          brand: 'yuj-greenbuild',
          title: 'Homeowner Diagnostic Checklist',
          angle: 'High-trust pre-repair questions backed by material longevity facts.',
          status: 'pending_approval',
        ),
      ],
      platformCapabilities: const {
        'instagram': true,
        'facebook': true,
        'linkedin': true,
        'youtube': false,
        'renderer': true,
        'gemini': true,
      },
    );
  }

  static List<Map<String, dynamic>> _listOf(Map<String, dynamic> map, String key) {
    final raw = map[key] ?? map['items'] ?? map['data'] ?? map['results'];
    if (raw is List) {
      return raw.whereType<Map<String, dynamic>>().toList();
    }
    return const [];
  }

  static List<PlatformBreakdown> _parseBreakdown(List<Map<String, dynamic>> groups) {
    var totalReach = 0;
    final parsed = <({String platform, int posts, int reach, int views, int eng})>[];
    for (final g in groups) {
      final metrics = g['metrics'];
      if (metrics is! Map<String, dynamic>) continue;
      int obs(String k) => ((metrics[k] as Map<String, dynamic>?)?['total_observed'] as num?)?.toInt() ?? 0;
      final reach = obs('reach');
      final views = obs('views');
      final eng = obs('likes') + obs('comments') + obs('saved') + obs('shares');
      totalReach += reach;
      parsed.add((
        platform: (g['platform'] ?? 'instagram').toString().toLowerCase(),
        posts: (g['published_posts'] as num?)?.toInt() ?? 0,
        reach: reach,
        views: views,
        eng: eng,
      ));
    }
    return parsed.map((p) {
      final base = p.reach > 0 ? p.reach : (p.views > 0 ? p.views : 1);
      final pct = totalReach > 0 ? ((p.reach / totalReach) * 100).round() : 0;
      return PlatformBreakdown(
        platform: p.platform,
        posts: p.posts,
        reach: p.reach,
        views: p.views,
        engagementRate: (p.eng / base) * 100,
        percentage: pct,
      );
    }).toList();
  }

  static Map<String, bool> _parseCaps(Object? raw) {
    if (raw is Map) {
      return raw.map((k, v) => MapEntry(k.toString(), v == true));
    }
    return const {'instagram': true, 'facebook': true, 'linkedin': true};
  }

  static String _hourLabel(int h) {
    final x = ((h % 24) + 24) % 24;
    final hour12 = x % 12 == 0 ? 12 : x % 12;
    return '$hour12 ${x < 12 ? 'AM' : 'PM'}';
  }

  static String _platformLabel(String key) {
    return switch (key.toLowerCase()) {
      'instagram' => 'Instagram',
      'facebook' => 'Facebook',
      'linkedin' => 'LinkedIn',
      'youtube' => 'YouTube',
      _ => key,
    };
  }
}
