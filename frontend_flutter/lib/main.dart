import 'package:material_ui/material_ui.dart';
import 'package:flutter_web_plugins/url_strategy.dart';
import 'package:go_router/go_router.dart';

import 'app/router.dart';
import 'data/repositories/studio_repository.dart';
import 'data/services/yuj_api_service.dart';
import 'ui/core/motion/quiet_motion.dart';
import 'ui/core/theme/quiet_tokens.dart';
import 'ui/features/overview/view_models/studio_view_model.dart';

void main() {
  usePathUrlStrategy();
  final apiService = YujApiService();
  final repository = StudioRepository(api: apiService);
  final viewModel = StudioViewModel(repository: repository)..initialize();
  runApp(YujStudioApp(viewModel: viewModel));
}

class YujStudioApp extends StatefulWidget {
  const YujStudioApp({super.key, required this.viewModel});

  final StudioViewModel viewModel;

  @override
  State<YujStudioApp> createState() => _YujStudioAppState();
}

class _YujStudioAppState extends State<YujStudioApp> {
  late final GoRouter _router;

  @override
  void initState() {
    super.initState();
    _router = buildStudioRouter(widget.viewModel);
  }

  @override
  void dispose() {
    _router.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return ListenableBuilder(
      listenable: widget.viewModel,
      builder: (context, _) {
        return MaterialApp.router(
          title: 'YUJ Studio — Marketing Intelligence OS',
          debugShowCheckedModeBanner: false,
          scrollBehavior: const QuietScrollBehavior(),
          themeMode: widget.viewModel.themeMode,
          theme: QuietTheme.buildThemeData(QuietTheme.light),
          darkTheme: QuietTheme.buildThemeData(QuietTheme.dark),
          routerConfig: _router,
        );
      },
    );
  }
}
