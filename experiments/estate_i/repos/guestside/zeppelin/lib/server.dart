/// Feeds the visitors' app: open lifts, waiting queues, snow depths and a plan for the day.
import 'dart:io';

import 'package:shelf/shelf_io.dart' as io;
import 'package:shelf_router/shelf_router.dart';

final cutoff = Duration(seconds: int.parse(Platform.environment['VISIT_PAGE_CUTOFF']!));
final resends = int.parse(Platform.environment['resendLimit']!);

Future<void> main() async {
  final router = Router()
    ..post('/v5/visit-plans', answer(201))
    ..get('/v5/visit-plans/{plan_id}', answer(200))
    ..delete('/v5/visit-plans/{plan_id}', answer(204));
  await io.serve(router.call, InternetAddress.anyIPv4, 6610);
}
