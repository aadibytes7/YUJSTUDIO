import 'dart:async';

import 'package:material_ui/material_ui.dart';

import '../../../../data/repositories/studio_repository.dart';
import '../../../../domain/models/studio_models.dart';

class StudioViewModel extends ChangeNotifier {
  StudioViewModel({required this.repository}) {
    _snapshot = StudioRepository.buildDemoSnapshot();
  }

  final StudioRepository repository;

  late StudioSnapshot _snapshot;
  StudioSnapshot get snapshot => _snapshot;

  bool _isLoading = false;
  bool get isLoading => _isLoading;

  bool _backendReachable = false;
  bool get backendReachable => _backendReachable;

  bool _needsLogin = false;
  bool get needsLogin => _needsLogin;

  ThemeMode _themeMode = ThemeMode.dark;
  ThemeMode get themeMode => _themeMode;

  int _pulsePeriodDays = 30;
  int get pulsePeriodDays => _pulsePeriodDays;

  final Map<String, bool> _pulseSeries = {
    'reach': true,
    'views': true,
    'eng': false,
  };
  Map<String, bool> get pulseSeries => Map.unmodifiable(_pulseSeries);

  int? _hoveredPulseIndex;
  int? get hoveredPulseIndex => _hoveredPulseIndex;

  final List<ToastMessage> _toasts = [];
  List<ToastMessage> get toasts => List.unmodifiable(_toasts);

  Future<void> initialize() async {
    _isLoading = true;
    notifyListeners();
    try {
      final res = await repository.loadWorkspace(periodDays: _pulsePeriodDays);
      _snapshot = res.snapshot;
      _backendReachable = res.backendReachable;
      _needsLogin = res.needsLogin;
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }

  Future<void> refresh() async {
    _isLoading = true;
    notifyListeners();
    try {
      final res = await repository.loadWorkspace(periodDays: _pulsePeriodDays);
      _snapshot = res.snapshot;
      _backendReachable = res.backendReachable;
      _needsLogin = res.needsLogin;
      pushToast('Telemetry refreshed', subtitle: '${_snapshot.insights.periodDays}-day window');
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }

  Future<bool> signIn({String email = '', required String password}) async {
    try {
      await repository.signIn(email: email, password: password);
      await refresh();
      return !_needsLogin;
    } catch (_) {
      pushToast('Sign-in failed', subtitle: 'Check credentials or backend CORS', isWarning: true);
      return false;
    }
  }

  void toggleTheme() {
    _themeMode = _themeMode == ThemeMode.dark ? ThemeMode.light : ThemeMode.dark;
    notifyListeners();
    pushToast(
      _themeMode == ThemeMode.dark ? 'Dark charcoal mode active' : 'Warm paper mode active',
    );
  }

  void setPulsePeriod(int days) {
    if (_pulsePeriodDays == days) return;
    _pulsePeriodDays = days;
    _snapshot = _snapshot.copyWith(
      insights: InsightsSummary(
        periodDays: days,
        publishedPosts: _snapshot.insights.publishedPosts,
        postsWithInsights: _snapshot.insights.postsWithInsights,
        timeSeries: _snapshot.insights.timeSeries,
        platformBreakdown: _snapshot.insights.platformBreakdown,
        posts: _snapshot.insights.posts,
      ),
    );
    notifyListeners();
    pushToast('Pulse window updated', subtitle: 'Last $days days');
  }

  void togglePulseSeries(String key) {
    if (!_pulseSeries.containsKey(key)) return;
    _pulseSeries[key] = !(_pulseSeries[key] ?? false);
    notifyListeners();
  }

  void setHoveredPulseIndex(int? index) {
    if (_hoveredPulseIndex == index) return;
    _hoveredPulseIndex = index;
    notifyListeners();
  }

  Future<void> toggleCampaignStatus(String id) async {
    final current = _snapshot.campaigns.where((c) => c.id == id).firstOrNull;
    if (current == null) return;
    final nextStatus = current.status == 'active' ? 'paused' : 'active';
    if (_snapshot.mode == StudioMode.live) {
      try {
        await repository.transitionLiveCampaign(id, nextStatus);
      } catch (_) {
        pushToast('Failed to update campaign on server', isWarning: true);
        return;
      }
    }
    final updated = _snapshot.campaigns.map((c) {
      if (c.id != id) return c;
      return c.copyWith(status: nextStatus);
    }).toList();
    _snapshot = _snapshot.copyWith(
      campaigns: updated,
      events: [
        ActivityEvent(action: 'campaign status updated', timestamp: DateTime.now()),
        ..._snapshot.events,
      ],
    );
    notifyListeners();
    pushToast('Campaign status updated');
  }

  Future<void> createCampaign({
    required String name,
    required String brand,
    required String objective,
  }) async {
    final trimmed = name.trim();
    if (trimmed.isEmpty) return;
    if (_snapshot.mode == StudioMode.live) {
      try {
        await repository.createLiveCampaign(name: trimmed, brand: brand, objective: objective);
        await refresh();
        return;
      } catch (_) {
        pushToast('Failed to create campaign on server', isWarning: true);
        return;
      }
    }
    final created = CampaignModel(
      id: 'cmp-${DateTime.now().millisecondsSinceEpoch}',
      name: trimmed,
      brand: brand,
      objective: objective,
      status: 'active',
      createdAt: DateTime.now(),
    );
    _snapshot = _snapshot.copyWith(
      campaigns: [created, ..._snapshot.campaigns],
      events: [
        ActivityEvent(action: 'campaign "$trimmed" launched', timestamp: DateTime.now()),
        ..._snapshot.events,
      ],
    );
    notifyListeners();
    pushToast('Campaign created', subtitle: trimmed);
  }

  Future<void> approveContent(String id) async {
    if (_snapshot.mode == StudioMode.live) {
      try {
        await repository.approveLiveContent(id);
      } catch (_) {
        pushToast('Failed to approve draft on server', isWarning: true);
        return;
      }
    }
    final updated = _snapshot.content.map((c) {
      if (c.id != id) return c;
      return c.copyWith(status: 'approved');
    }).toList();
    _snapshot = _snapshot.copyWith(
      content: updated,
      events: [
        ActivityEvent(action: 'draft approved for scheduling', timestamp: DateTime.now()),
        ..._snapshot.events,
      ],
    );
    notifyListeners();
    pushToast('Draft approved', subtitle: 'Cleared human review gate');
  }

  Future<void> requestContentChanges(String id) async {
    if (_snapshot.mode == StudioMode.live) {
      try {
        await repository.requestLiveChanges(id);
      } catch (_) {
        pushToast('Failed to request changes on server', isWarning: true);
        return;
      }
    }
    final updated = _snapshot.content.map((c) {
      if (c.id != id) return c;
      return c.copyWith(status: 'changes_requested');
    }).toList();
    _snapshot = _snapshot.copyWith(
      content: updated,
      events: [
        ActivityEvent(action: 'revisions requested on draft', timestamp: DateTime.now()),
        ..._snapshot.events,
      ],
    );
    notifyListeners();
    pushToast('Changes requested', isWarning: true);
  }

  void createDraftFromLab({
    required String brand,
    required String platform,
    required String caption,
    required String format,
  }) {
    final id = 'cnt-${DateTime.now().millisecondsSinceEpoch}';
    final draft = ContentItemModel(
      id: id,
      brand: brand,
      campaignId: _snapshot.campaigns.firstOrNull?.id ?? 'default',
      platform: platform,
      caption: caption.trim(),
      status: 'draft',
      format: format,
      qualityScore: 91,
      createdAt: DateTime.now(),
    );
    final prod = ProductionJobModel(
      id: 'prod-${DateTime.now().millisecondsSinceEpoch}',
      status: 'imported',
      templateName: 'Engine15 · $format',
      createdAt: DateTime.now(),
    );
    _snapshot = _snapshot.copyWith(
      content: [draft, ..._snapshot.content],
      production: [prod, ..._snapshot.production],
      events: [
        ActivityEvent(action: 'creative draft synthesized ($platform)', timestamp: DateTime.now()),
        ..._snapshot.events,
      ],
    );
    notifyListeners();
    pushToast('Draft sent to Review Queue', subtitle: 'Engine15 deterministic render');
  }

  Future<void> scheduleApprovedContent(String contentId) async {
    final item = _snapshot.content.where((c) => c.id == contentId).firstOrNull;
    if (item == null) return;
    final runAt = DateTime.now().add(const Duration(days: 1, hours: 3));
    if (_snapshot.mode == StudioMode.live) {
      try {
        await repository.scheduleLiveContent(contentId, runAt);
        await refresh();
        return;
      } catch (_) {
        pushToast('Failed to schedule post on server', isWarning: true);
        return;
      }
    }
    final job = PublishJobModel(
      id: 'job-${DateTime.now().millisecondsSinceEpoch}',
      contentId: item.id,
      platform: item.platform,
      status: 'scheduled',
      scheduledAt: runAt,
    );
    _snapshot = _snapshot.copyWith(
      jobs: [job, ..._snapshot.jobs],
      events: [
        ActivityEvent(action: 'post queued for ${item.platform}', timestamp: DateTime.now()),
        ..._snapshot.events,
      ],
    );
    notifyListeners();
    pushToast('Scheduled on calendar', subtitle: item.platform.toUpperCase());
  }

  void approveStrategy(String id) {
    final updated = _snapshot.strategies.map((s) {
      return s.id == id ? s.copyWith(status: 'active') : s;
    }).toList();
    _snapshot = _snapshot.copyWith(strategies: updated);
    notifyListeners();
    pushToast('Strategy activated');
  }

  void resetDemoData() {
    _snapshot = StudioRepository.buildDemoSnapshot(periodDays: _pulsePeriodDays);
    notifyListeners();
    pushToast('Demo workspace reset');
  }

  void pushToast(String title, {String? subtitle, bool isWarning = false}) {
    final id = '${DateTime.now().microsecondsSinceEpoch}-${_toasts.length}';
    _toasts.insert(0, ToastMessage(id: id, title: title, subtitle: subtitle, isWarning: isWarning));
    if (_toasts.length > 4) {
      _toasts.removeLast();
    }
    notifyListeners();
    Timer(const Duration(seconds: 4), () {
      dismissToast(id);
    });
  }

  void dismissToast(String id) {
    final before = _toasts.length;
    _toasts.removeWhere((t) => t.id == id);
    if (_toasts.length != before) {
      notifyListeners();
    }
  }
}
