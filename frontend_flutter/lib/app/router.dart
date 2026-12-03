import 'package:material_ui/material_ui.dart';
import 'package:go_router/go_router.dart';

import '../../domain/models/studio_models.dart';
import '../ui/core/motion/quiet_motion.dart';
import '../ui/core/widgets/quiet_shell.dart';
import '../ui/features/overview/view_models/studio_view_model.dart';
import '../ui/features/overview/views/overview_view.dart';
import '../ui/features/workspaces/views/workspace_views.dart';

GoRouter buildStudioRouter(StudioViewModel viewModel) {
  Page<void> smoothPage(GoRouterState state, Widget child) {
    return CustomTransitionPage<void>(
      key: state.pageKey,
      transitionDuration: QuietCurves.medium,
      reverseTransitionDuration: QuietCurves.fast,
      child: child,
      transitionsBuilder: (context, animation, _, child) {
        if (MediaQuery.disableAnimationsOf(context)) return child;
        final curved = CurvedAnimation(
          parent: animation,
          curve: QuietCurves.easeOutExpo,
        );
        return FadeTransition(
          opacity: curved,
          child: SlideTransition(
            position: Tween<Offset>(
              begin: const Offset(0, 0.02),
              end: Offset.zero,
            ).animate(curved),
            child: child,
          ),
        );
      },
    );
  }

  return GoRouter(
    initialLocation: AppDestination.overview.path,
    routes: [
      ShellRoute(
        builder: (context, state, child) => QuietShell(
          viewModel: viewModel,
          currentLocation: state.uri.path,
          child: child,
        ),
        routes: [
          GoRoute(
            path: AppDestination.overview.path,
            pageBuilder: (_, state) => smoothPage(state, OverviewView(viewModel: viewModel)),
          ),
          GoRoute(
            path: AppDestination.campaigns.path,
            pageBuilder: (_, state) => smoothPage(state, CampaignsView(viewModel: viewModel)),
          ),
          GoRoute(
            path: AppDestination.planner.path,
            pageBuilder: (_, state) => smoothPage(state, PlannerView(viewModel: viewModel)),
          ),
          GoRoute(
            path: AppDestination.creative.path,
            pageBuilder: (_, state) => smoothPage(state, CreativeLabView(viewModel: viewModel)),
          ),
          GoRoute(
            path: AppDestination.reviews.path,
            pageBuilder: (_, state) => smoothPage(state, ReviewsView(viewModel: viewModel)),
          ),
          GoRoute(
            path: AppDestination.calendar.path,
            pageBuilder: (_, state) => smoothPage(state, CalendarView(viewModel: viewModel)),
          ),
          GoRoute(
            path: AppDestination.intelligence.path,
            pageBuilder: (_, state) => smoothPage(state, IntelligenceView(viewModel: viewModel)),
          ),
          GoRoute(
            path: AppDestination.analytics.path,
            pageBuilder: (_, state) => smoothPage(state, AnalyticsView(viewModel: viewModel)),
          ),
          GoRoute(
            path: AppDestination.operations.path,
            pageBuilder: (_, state) => smoothPage(state, OperationsView(viewModel: viewModel)),
          ),
          GoRoute(
            path: AppDestination.settings.path,
            pageBuilder: (_, state) => smoothPage(state, SettingsView(viewModel: viewModel)),
          ),
        ],
      ),
    ],
  );
}
