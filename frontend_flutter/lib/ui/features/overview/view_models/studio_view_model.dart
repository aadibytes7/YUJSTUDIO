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

  bool _loadingAccounts = false;
  bool get loadingAccounts => _loadingAccounts;

  bool _loadingCampaigns = false;
  bool get loadingCampaigns => _loadingCampaigns;

  bool _loadingContent = false;
  bool _loadingJobs = false;
  bool _loadingProduction = false;
  bool get loadingPipeline => _loadingContent || _loadingJobs || _loadingProduction;

  bool _loadingAnalytics = false;
  bool get loadingAnalytics => _loadingAnalytics;

  bool get loadingKpis =>
      _loadingAccounts || _loadingCampaigns || loadingPipeline || _loadingAnalytics;

  bool get loadingActivity => _loadingCampaigns || loadingPipeline;

  int _loadGen = 0;

  final Map<String, String> _sectionErrors = {};
  Map<String, String> get sectionErrors => Map.unmodifiable(_sectionErrors);
  bool get hasSectionErrors => _sectionErrors.isNotEmpty;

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
    await _loadProgressive(showToastOnDone: false);
  }

  Future<void> refresh() async {
    await _loadProgressive(showToastOnDone: true);
  }

  void _setAllSectionLoading(bool value) {
    _isLoading = value;
    _loadingAccounts = value;
    _loadingCampaigns = value;
    _loadingContent = value;
    _loadingJobs = value;
    _loadingProduction = value;
    _loadingAnalytics = value;
  }

  Future<void> _loadProgressive({required bool showToastOnDone}) async {
    final gen = ++_loadGen;
    _sectionErrors.clear();
    _setAllSectionLoading(true);
    notifyListeners();

    final session = await repository.fetchSessionState();
    if (gen != _loadGen) return;

    if (!session.backendReachable) {
      _backendReachable = false;
      _needsLogin = false;
      _setAllSectionLoading(false);
      notifyListeners();
      return;
    }

    if (!session.isLive) {
      _backendReachable = true;
      _needsLogin = false;
      _snapshot = StudioRepository.buildDemoSnapshot(periodDays: _pulsePeriodDays).copyWith(
        platformCapabilities: session.platformCapabilities,
      );
      _setAllSectionLoading(false);
      notifyListeners();
      if (showToastOnDone) {
        pushToast('Telemetry refreshed', subtitle: '${_snapshot.insights.periodDays}-day window');
      }
      return;
    }

    if (session.needsLogin) {
      _backendReachable = true;
      _needsLogin = true;
      _setAllSectionLoading(false);
      notifyListeners();
      return;
    }

    _backendReachable = true;
    _needsLogin = false;
    // Never show demo data as live data; start from an empty live snapshot on first live load.
    if (_snapshot.mode != StudioMode.live) {
      _snapshot = StudioRepository.buildEmptySnapshot(
        mode: StudioMode.live,
        periodDays: _pulsePeriodDays,
        userName: session.userName,
        workspaceName: session.workspaceName,
        platformCapabilities: session.platformCapabilities,
      );
    } else {
      _snapshot = _snapshot.copyWith(
        mode: StudioMode.live,
        userName: session.userName,
        workspaceName: session.workspaceName,
        platformCapabilities: session.platformCapabilities,
      );
    }
    notifyListeners();

    Future<void> runSection(
      String key,
      Future<void> Function() task,
      void Function() onClearLoading,
    ) async {
      try {
        await task();
        if (gen == _loadGen) {
          _sectionErrors.remove(key);
        }
      } catch (err) {
        if (gen == _loadGen) {
          _sectionErrors[key] = err.toString();
        }
      } finally {
        if (gen == _loadGen) {
          onClearLoading();
          notifyListeners();
        }
      }
    }

    await Future.wait([
      runSection('accounts', () async {
        final accounts = await repository.fetchAccounts();
        if (gen == _loadGen) {
          _snapshot = _snapshot.copyWith(accounts: accounts);
        }
      }, () => _loadingAccounts = false),
      runSection('campaigns', () async {
        final campaigns = await repository.fetchCampaigns();
        if (gen == _loadGen) {
          _snapshot = _snapshot.copyWith(campaigns: campaigns);
        }
      }, () => _loadingCampaigns = false),
      runSection('content', () async {
        final content = await repository.fetchContent();
        if (gen == _loadGen) {
          _snapshot = _snapshot.copyWith(content: content);
        }
      }, () => _loadingContent = false),
      runSection('jobs', () async {
        final jobs = await repository.fetchJobs();
        if (gen == _loadGen) {
          _snapshot = _snapshot.copyWith(jobs: jobs);
        }
      }, () => _loadingJobs = false),
      runSection('production', () async {
        final production = await repository.fetchProductionJobs();
        if (gen == _loadGen) {
          _snapshot = _snapshot.copyWith(production: production);
        }
      }, () => _loadingProduction = false),
      runSection('analytics', () async {
        final insights = await repository.fetchInsights(periodDays: _pulsePeriodDays);
        if (gen == _loadGen) {
          _snapshot = _snapshot.copyWith(insights: insights);
        }
      }, () => _loadingAnalytics = false),
    ]);

    if (gen != _loadGen) return;
    _isLoading = false;
    notifyListeners();
    if (showToastOnDone) {
      if (_sectionErrors.isNotEmpty) {
        pushToast(
          'Partial refresh',
          subtitle: '${_sectionErrors.length} section(s) failed — tap Retry',
          isWarning: true,
        );
      } else {
        pushToast('Telemetry refreshed', subtitle: '${_snapshot.insights.periodDays}-day window');
      }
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
    if (_snapshot.mode == StudioMode.live && !_needsLogin) {
      _loadingAnalytics = true;
      notifyListeners();
      final gen = _loadGen;
      repository.fetchInsights(periodDays: days).then((insights) {
        if (gen == _loadGen && _pulsePeriodDays == days) {
          _snapshot = _snapshot.copyWith(insights: insights);
        }
      }).catchError((_) {
        // Keep existing chart data if period refresh fails.
      }).whenComplete(() {
        if (gen == _loadGen) {
          _loadingAnalytics = false;
          notifyListeners();
        }
      });
    } else {
      notifyListeners();
    }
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
