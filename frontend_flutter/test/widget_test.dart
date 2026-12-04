import 'dart:convert';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:material_ui/material_ui.dart';
import 'package:yuj_studio_flutter/data/repositories/studio_repository.dart';
import 'package:yuj_studio_flutter/data/services/yuj_api_service.dart';
import 'package:yuj_studio_flutter/domain/models/studio_models.dart';
import 'package:yuj_studio_flutter/main.dart';
import 'package:yuj_studio_flutter/ui/features/overview/view_models/studio_view_model.dart';

void main() {
  group('StudioRepository real-data rules', () {
    test('computeFlow7Days returns null when items have no timestamps', () {
      const items = [
        CampaignModel(
          id: 'c1',
          name: 'Test',
          brand: 'yuj',
          objective: 'awareness',
          status: 'active',
        ),
      ];
      expect(StudioRepository.computeFlow7Days(items, (c) => c.createdAt), isNull);
    });

    test('computeFlow7Days splits current 7d vs previous 7d accurately', () {
      final now = DateTime(2026, 12, 1, 12);
      final items = [
        CampaignModel(
          id: 'c1',
          name: 'Recent',
          brand: 'yuj',
          objective: 'awareness',
          status: 'active',
          createdAt: now.subtract(const Duration(days: 2)),
        ),
        CampaignModel(
          id: 'c2',
          name: 'Prev',
          brand: 'yuj',
          objective: 'awareness',
          status: 'active',
          createdAt: now.subtract(const Duration(days: 10)),
        ),
      ];
      final flow = StudioRepository.computeFlow7Days(
        items,
        (c) => c.createdAt,
        now: now,
      );
      expect(flow, isNotNull);
      expect(flow!.current7d, 1);
      expect(flow.previous7d, 1);
    });

    test('computeBestWindow withholds best window when fewer than 5 posts exist', () {
      final res = StudioRepository.computeBestWindow([
        MeasuredPost(
          id: 'p1',
          title: 'Post 1',
          platform: 'instagram',
          publishedAt: DateTime(2026, 11, 20, 10),
          reach: 1000,
          views: 1200,
          engagements: 100,
        ),
      ]);
      expect(res.enough, isFalse);
      expect(res.have, 1);
    });

    test('buildCopilotInsights outputs evidence-backed actions', () {
      final demo = StudioRepository.buildDemoSnapshot();
      final insights = StudioRepository.buildCopilotInsights(demo);
      expect(insights, isNotEmpty);
      for (final ins in insights) {
        expect(ins.evidence, isNotEmpty);
        expect(ins.cta, isNotEmpty);
      }
    });

    test('live backend hydration captures CSRF and sends it on mutations', () async {
      String? capturedCsrf;
      final mockClient = MockClient((req) async {
        if (req.url.path == '/api/config') {
          return http.Response(jsonEncode({'mode': 'live', 'platform_capabilities': {'instagram': true}}), 200);
        }
        if (req.url.path == '/api/session') {
          return http.Response(jsonEncode({'authenticated': true, 'user': 'Ada', 'csrf': 'csrf-xyz'}), 200);
        }
        if (req.url.path == '/api/social/v1/accounts') {
          return http.Response(jsonEncode([{'id': 'a1', 'platform': 'instagram', 'handle': '@ada', 'ready': true}]), 200);
        }
        if (req.url.path == '/api/social/v1/campaigns' ||
            req.url.path == '/api/social/v1/content' ||
            req.url.path == '/api/social/v1/jobs' ||
            req.url.path == '/api/social/v1/production/jobs') {
          return http.Response('[]', 200);
        }
        if (req.url.path == '/api/social/v1/analytics/overview') {
          return http.Response(jsonEncode({'period_days': 30, 'published_posts': 0, 'posts_with_insights': 0, 'time_series': <Object>[], 'groups': <Object>[]}), 200);
        }
        if (req.method == 'POST' && req.url.path == '/api/social/v1/content/cnt-1/approve') {
          capturedCsrf = req.headers['X-CSRF-Token'];
          return http.Response('{}', 200);
        }
        return http.Response('Not found', 404);
      });

      final repo = StudioRepository(api: YujApiService(client: mockClient));
      final loaded = await repo.loadWorkspace();
      expect(loaded.backendReachable, isTrue);
      expect(loaded.snapshot.mode, StudioMode.live);
      expect(loaded.snapshot.accounts.length, 1);
      expect(loaded.snapshot.campaigns, isEmpty);

      await repo.approveLiveContent('cnt-1');
      expect(capturedCsrf, 'csrf-xyz');
    });
  });

  group('YujStudioApp UI & LearnLoop motion shell', () {
    StudioViewModel createVm() => StudioViewModel(
          repository: StudioRepository(api: YujApiService()),
        );

    testWidgets('renders Command Center, toggles Pulse series, navigates via Dock, and toggles theme',
        (tester) async {
      tester.view.physicalSize = const Size(1440, 900);
      tester.view.devicePixelRatio = 1.0;
      addTearDown(tester.view.resetPhysicalSize);

      final vm = createVm();
      await tester.pumpWidget(YujStudioApp(viewModel: vm));
      await tester.pump(const Duration(milliseconds: 800));

      expect(find.textContaining('IN SYNC.'), findsOneWidget);
      expect(find.text('Active Campaigns'), findsOneWidget);
      expect(find.text('Awaiting Approval'), findsOneWidget);
      expect(find.text('Marketing Operations Pulse'), findsOneWidget);
      expect(find.text('YUJ AI Copilot'), findsOneWidget);
      expect(find.text('Campaign Activity'), findsOneWidget);

      // Toggle Engagement series pill (scroll into center clear of floating top pill)
      final engFinder = find.byKey(const Key('pulse_toggle_engagement'));
      await Scrollable.ensureVisible(
        tester.element(engFinder),
        alignment: 0.4,
      );
      await tester.pump(const Duration(milliseconds: 100));
      await tester.tap(engFinder);
      await tester.pump(const Duration(milliseconds: 250));
      expect(vm.pulseSeries['eng'], isTrue);

      // Toggle light/dark theme
      expect(vm.themeMode, ThemeMode.dark);
      await tester.tap(find.byKey(const Key('theme_toggle_btn')));
      await tester.pump(const Duration(milliseconds: 250));
      expect(vm.themeMode, ThemeMode.light);

      // Navigate to Campaigns via Dock
      await tester.tap(find.byKey(const Key('dock_campaigns')));
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 600));
      expect(find.text('CAMPAIGNS.'), findsOneWidget);

      // Navigate to Review Queue via Dock and approve a draft
      await tester.tap(find.byKey(const Key('dock_reviews')));
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 600));
      expect(find.text('REVIEW QUEUE.'), findsOneWidget);
      final beforeDrafts = vm.snapshot.content.where((c) => c.status == 'draft').length;
      await tester.tap(find.text('Approve').first);
      await tester.pump(const Duration(milliseconds: 300));
      final afterDrafts = vm.snapshot.content.where((c) => c.status == 'draft').length;
      expect(afterDrafts, beforeDrafts - 1);

      // Flush pending toast auto-dismiss timers cleanly
      await tester.pump(const Duration(seconds: 5));
    });

    testWidgets('adapts cleanly at 390px mobile width without overflow errors', (tester) async {
      tester.view.physicalSize = const Size(390, 844);
      tester.view.devicePixelRatio = 1.0;
      addTearDown(tester.view.resetPhysicalSize);

      final vm = createVm();
      await tester.pumpWidget(YujStudioApp(viewModel: vm));
      await tester.pump(const Duration(milliseconds: 800));

      expect(find.text('Active Campaigns'), findsOneWidget);
      expect(tester.takeException(), isNull);
    });

    test('progressive loading isolates partial API failure and clears section flags', () async {
      final mockClient = MockClient((req) async {
        if (req.url.path == '/api/config') {
          return http.Response(jsonEncode({'mode': 'live', 'platform_capabilities': {'instagram': true}}), 200);
        }
        if (req.url.path == '/api/session') {
          return http.Response(jsonEncode({'authenticated': true, 'user': 'Ada', 'csrf': 'csrf-1'}), 200);
        }
        if (req.url.path == '/api/social/v1/accounts') {
          return http.Response(jsonEncode([{'id': 'a1', 'platform': 'instagram', 'handle': '@ada', 'ready': true}]), 200);
        }
        if (req.url.path == '/api/social/v1/analytics/overview') {
          return http.Response('Internal Error', 500);
        }
        return http.Response('[]', 200);
      });

      final vm = StudioViewModel(
        repository: StudioRepository(api: YujApiService(client: mockClient)),
      );
      await vm.initialize();

      expect(vm.backendReachable, isTrue);
      expect(vm.snapshot.mode, StudioMode.live);
      expect(vm.snapshot.accounts.length, 1);
      expect(vm.hasSectionErrors, isTrue);
      expect(vm.sectionErrors.containsKey('analytics'), isTrue);
      expect(vm.loadingAccounts, isFalse);
      expect(vm.loadingCampaigns, isFalse);
      expect(vm.loadingPipeline, isFalse);
      expect(vm.loadingAnalytics, isFalse);
      expect(vm.loadingKpis, isFalse);
      expect(vm.isLoading, isFalse);
    });
  });
}
