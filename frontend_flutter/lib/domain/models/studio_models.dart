import 'package:material_ui/material_ui.dart';

/// Deployment mode matching the FastAPI `/api/config` contract.
enum StudioMode { demo, live }

/// All 10 YUJ Studio workspace routes exposed in the floating dock & palette.
enum AppDestination {
  overview(
    path: '/',
    indexTag: '01',
    label: 'Command Center',
    shortLabel: 'Command',
    icon: Icons.grid_view_rounded,
  ),
  campaigns(
    path: '/campaigns',
    indexTag: '02',
    label: 'Campaigns',
    shortLabel: 'Campaigns',
    icon: Icons.campaign_rounded,
  ),
  planner(
    path: '/planner',
    indexTag: '03',
    label: 'Content Planner',
    shortLabel: 'Planner',
    icon: Icons.view_week_rounded,
  ),
  creative(
    path: '/creative',
    indexTag: '04',
    label: 'Creative Lab',
    shortLabel: 'Creative',
    icon: Icons.auto_awesome_rounded,
  ),
  reviews(
    path: '/reviews',
    indexTag: '05',
    label: 'Review Queue',
    shortLabel: 'Reviews',
    icon: Icons.fact_check_rounded,
  ),
  calendar(
    path: '/calendar',
    indexTag: '06',
    label: 'Publishing Calendar',
    shortLabel: 'Calendar',
    icon: Icons.calendar_month_rounded,
  ),
  intelligence(
    path: '/intelligence',
    indexTag: '07',
    label: 'AI Intelligence',
    shortLabel: 'AI Intel',
    icon: Icons.bolt_rounded,
  ),
  analytics(
    path: '/analytics',
    indexTag: '08',
    label: 'Performance',
    shortLabel: 'Analytics',
    icon: Icons.show_chart_rounded,
  ),
  operations(
    path: '/operations',
    indexTag: '09',
    label: 'Pipeline Health',
    shortLabel: 'Pipeline',
    icon: Icons.hub_rounded,
  ),
  settings(
    path: '/settings',
    indexTag: '10',
    label: 'Connections & Settings',
    shortLabel: 'Settings',
    icon: Icons.tune_rounded,
  );

  const AppDestination({
    required this.path,
    required this.indexTag,
    required this.label,
    required this.shortLabel,
    required this.icon,
  });

  final String path;
  final String indexTag;
  final String label;
  final String shortLabel;
  final IconData icon;

  static AppDestination fromPath(String location) {
    for (final d in values) {
      if (d.path == location) return d;
    }
    return AppDestination.overview;
  }
}

@immutable
class AccountModel {
  const AccountModel({
    required this.id,
    required this.brand,
    required this.platform,
    required this.handle,
    required this.ready,
    this.healthStatus = 'healthy',
  });

  final String id;
  final String brand;
  final String platform;
  final String handle;
  final bool ready;
  final String healthStatus;

  factory AccountModel.fromJson(Map<String, dynamic> json) {
    return AccountModel(
      id: (json['id'] ?? '').toString(),
      brand: (json['brand'] ?? 'yuj-foundation').toString(),
      platform: (json['platform'] ?? 'instagram').toString().toLowerCase(),
      handle: (json['handle'] ?? json['username'] ?? '@yujstudio').toString(),
      ready: json['ready'] == true || json['status'] == 'connected',
      healthStatus: (json['health_status'] ?? 'healthy').toString(),
    );
  }
}

@immutable
class CampaignModel {
  const CampaignModel({
    required this.id,
    required this.name,
    required this.brand,
    required this.objective,
    required this.status,
    this.createdAt,
  });

  final String id;
  final String name;
  final String brand;
  final String objective;
  final String status;
  final DateTime? createdAt;

  CampaignModel copyWith({String? status}) {
    return CampaignModel(
      id: id,
      name: name,
      brand: brand,
      objective: objective,
      status: status ?? this.status,
      createdAt: createdAt,
    );
  }

  factory CampaignModel.fromJson(Map<String, dynamic> json) {
    return CampaignModel(
      id: (json['id'] ?? '').toString(),
      name: (json['name'] ?? 'Untitled Campaign').toString(),
      brand: (json['brand'] ?? 'yuj-foundation').toString(),
      objective: (json['objective'] ?? 'awareness').toString(),
      status: (json['status'] ?? 'draft').toString(),
      createdAt: _parseDate(json['created_at']),
    );
  }
}

@immutable
class PlanSlotModel {
  const PlanSlotModel({
    required this.id,
    required this.dayLabel,
    required this.topic,
    required this.platform,
    required this.state,
  });

  final String id;
  final String dayLabel;
  final String topic;
  final String platform;
  final String state;
}

@immutable
class PlanModel {
  const PlanModel({
    required this.id,
    required this.brand,
    required this.title,
    required this.slots,
  });

  final String id;
  final String brand;
  final String title;
  final List<PlanSlotModel> slots;
}

@immutable
class ContentItemModel {
  const ContentItemModel({
    required this.id,
    required this.brand,
    required this.campaignId,
    required this.platform,
    required this.caption,
    required this.status,
    this.altText = '',
    this.format = 'portrait',
    this.qualityScore,
    this.createdAt,
  });

  final String id;
  final String brand;
  final String campaignId;
  final String platform;
  final String caption;
  final String status;
  final String altText;
  final String format;
  final int? qualityScore;
  final DateTime? createdAt;

  ContentItemModel copyWith({String? status, String? caption}) {
    return ContentItemModel(
      id: id,
      brand: brand,
      campaignId: campaignId,
      platform: platform,
      caption: caption ?? this.caption,
      status: status ?? this.status,
      altText: altText,
      format: format,
      qualityScore: qualityScore,
      createdAt: createdAt,
    );
  }

  factory ContentItemModel.fromJson(Map<String, dynamic> json) {
    return ContentItemModel(
      id: (json['id'] ?? '').toString(),
      brand: (json['brand'] ?? 'yuj-foundation').toString(),
      campaignId: (json['campaign_id'] ?? '').toString(),
      platform: (json['platform'] ?? 'instagram').toString().toLowerCase(),
      caption: (json['caption'] ?? '').toString(),
      status: (json['status'] ?? 'draft').toString(),
      altText: (json['alt_text'] ?? '').toString(),
      format: (json['format'] ?? 'portrait').toString(),
      qualityScore: (json['quality_score'] as num?)?.toInt(),
      createdAt: _parseDate(json['created_at']),
    );
  }
}

@immutable
class PublishJobModel {
  const PublishJobModel({
    required this.id,
    required this.contentId,
    required this.platform,
    required this.status,
    this.scheduledAt,
    this.remotePostId,
  });

  final String id;
  final String contentId;
  final String platform;
  final String status;
  final DateTime? scheduledAt;
  final String? remotePostId;

  PublishJobModel copyWith({String? status, DateTime? scheduledAt}) {
    return PublishJobModel(
      id: id,
      contentId: contentId,
      platform: platform,
      status: status ?? this.status,
      scheduledAt: scheduledAt ?? this.scheduledAt,
      remotePostId: remotePostId,
    );
  }

  factory PublishJobModel.fromJson(Map<String, dynamic> json) {
    return PublishJobModel(
      id: (json['id'] ?? '').toString(),
      contentId: (json['content_id'] ?? '').toString(),
      platform: (json['platform'] ?? 'instagram').toString().toLowerCase(),
      status: (json['status'] ?? 'scheduled').toString(),
      scheduledAt: _parseDate(json['run_at'] ?? json['scheduled_at']),
      remotePostId: json['remote_post_id']?.toString(),
    );
  }
}

@immutable
class ProductionJobModel {
  const ProductionJobModel({
    required this.id,
    required this.status,
    required this.templateName,
    this.createdAt,
  });

  final String id;
  final String status;
  final String templateName;
  final DateTime? createdAt;

  factory ProductionJobModel.fromJson(Map<String, dynamic> json) {
    return ProductionJobModel(
      id: (json['id'] ?? '').toString(),
      status: (json['status'] ?? 'queued').toString(),
      templateName: (json['template_id'] ?? json['template_name'] ?? 'Engine15').toString(),
      createdAt: _parseDate(json['created_at']),
    );
  }
}

@immutable
class TimeSeriesPoint {
  const TimeSeriesPoint({
    required this.date,
    this.reach,
    this.views,
    this.likes,
    this.comments,
    this.saved,
    this.shares,
    this.engagements,
  });

  final String date;
  final double? reach;
  final double? views;
  final double? likes;
  final double? comments;
  final double? saved;
  final double? shares;
  final double? engagements;

  double? get computedEngagement {
    if (engagements != null) return engagements;
    final parts = [likes, comments, saved, shares];
    if (parts.any((p) => p != null)) {
      return parts.fold<double>(0, (acc, v) => acc + (v ?? 0));
    }
    return null;
  }

  factory TimeSeriesPoint.fromJson(Map<String, dynamic> json) {
    return TimeSeriesPoint(
      date: (json['date'] ?? '').toString(),
      reach: (json['reach'] as num?)?.toDouble(),
      views: (json['views'] as num?)?.toDouble(),
      likes: (json['likes'] as num?)?.toDouble(),
      comments: (json['comments'] as num?)?.toDouble(),
      saved: (json['saved'] as num?)?.toDouble(),
      shares: (json['shares'] as num?)?.toDouble(),
      engagements: (json['engagements'] as num?)?.toDouble(),
    );
  }
}

@immutable
class PlatformBreakdown {
  const PlatformBreakdown({
    required this.platform,
    required this.posts,
    required this.reach,
    required this.views,
    required this.engagementRate,
    required this.percentage,
  });

  final String platform;
  final int posts;
  final int reach;
  final int views;
  final double engagementRate;
  final int percentage;
}

@immutable
class MeasuredPost {
  const MeasuredPost({
    required this.id,
    required this.title,
    required this.platform,
    required this.publishedAt,
    required this.reach,
    required this.views,
    required this.engagements,
  });

  final String id;
  final String title;
  final String platform;
  final DateTime? publishedAt;
  final int reach;
  final int views;
  final int engagements;
}

@immutable
class InsightsSummary {
  const InsightsSummary({
    required this.periodDays,
    required this.publishedPosts,
    required this.postsWithInsights,
    required this.timeSeries,
    required this.platformBreakdown,
    required this.posts,
  });

  final int periodDays;
  final int publishedPosts;
  final int postsWithInsights;
  final List<TimeSeriesPoint> timeSeries;
  final List<PlatformBreakdown> platformBreakdown;
  final List<MeasuredPost> posts;

  int get totalReach => platformBreakdown.fold<int>(0, (s, p) => s + p.reach);
  int get totalViews => platformBreakdown.fold<int>(0, (s, p) => s + p.views);
}

@immutable
class CopilotInsight {
  const CopilotInsight({
    required this.id,
    required this.priority,
    required this.accentHex,
    required this.icon,
    required this.title,
    required this.body,
    required this.evidence,
    required this.destination,
    required this.cta,
  });

  final String id;
  final int priority;
  final Color accentHex;
  final IconData icon;
  final String title;
  final String body;
  final String evidence;
  final AppDestination destination;
  final String cta;
}

@immutable
class ActivityEvent {
  const ActivityEvent({
    required this.action,
    required this.timestamp,
  });

  final String action;
  final DateTime timestamp;
}

@immutable
class StrategyCardModel {
  const StrategyCardModel({
    required this.id,
    required this.brand,
    required this.title,
    required this.angle,
    required this.status,
  });

  final String id;
  final String brand;
  final String title;
  final String angle;
  final String status;

  StrategyCardModel copyWith({String? status}) {
    return StrategyCardModel(
      id: id,
      brand: brand,
      title: title,
      angle: angle,
      status: status ?? this.status,
    );
  }
}

@immutable
class ToastMessage {
  const ToastMessage({
    required this.id,
    required this.title,
    this.subtitle,
    this.isWarning = false,
  });

  final String id;
  final String title;
  final String? subtitle;
  final bool isWarning;
}

@immutable
class StudioSnapshot {
  const StudioSnapshot({
    required this.mode,
    required this.userName,
    required this.workspaceName,
    required this.accounts,
    required this.campaigns,
    required this.plans,
    required this.content,
    required this.jobs,
    required this.production,
    required this.insights,
    required this.events,
    required this.strategies,
    required this.platformCapabilities,
  });

  final StudioMode mode;
  final String userName;
  final String workspaceName;
  final List<AccountModel> accounts;
  final List<CampaignModel> campaigns;
  final List<PlanModel> plans;
  final List<ContentItemModel> content;
  final List<PublishJobModel> jobs;
  final List<ProductionJobModel> production;
  final InsightsSummary insights;
  final List<ActivityEvent> events;
  final List<StrategyCardModel> strategies;
  final Map<String, bool> platformCapabilities;

  StudioSnapshot copyWith({
    StudioMode? mode,
    String? userName,
    String? workspaceName,
    List<AccountModel>? accounts,
    List<CampaignModel>? campaigns,
    List<PlanModel>? plans,
    List<ContentItemModel>? content,
    List<PublishJobModel>? jobs,
    List<ProductionJobModel>? production,
    InsightsSummary? insights,
    List<ActivityEvent>? events,
    List<StrategyCardModel>? strategies,
    Map<String, bool>? platformCapabilities,
  }) {
    return StudioSnapshot(
      mode: mode ?? this.mode,
      userName: userName ?? this.userName,
      workspaceName: workspaceName ?? this.workspaceName,
      accounts: accounts ?? this.accounts,
      campaigns: campaigns ?? this.campaigns,
      plans: plans ?? this.plans,
      content: content ?? this.content,
      jobs: jobs ?? this.jobs,
      production: production ?? this.production,
      insights: insights ?? this.insights,
      events: events ?? this.events,
      strategies: strategies ?? this.strategies,
      platformCapabilities: platformCapabilities ?? this.platformCapabilities,
    );
  }
}

DateTime? _parseDate(Object? raw) {
  if (raw == null) return null;
  if (raw is DateTime) return raw;
  return DateTime.tryParse(raw.toString());
}
