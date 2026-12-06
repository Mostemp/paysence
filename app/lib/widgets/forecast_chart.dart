import 'dart:math' as math;
import 'package:flutter/material.dart';
import '../theme/paysence_theme.dart';

class ForecastChart extends StatelessWidget {
  final List<Map<String, dynamic>> days;
  final double safetyThreshold;

  const ForecastChart({
    super.key,
    required this.days,
    required this.safetyThreshold,
  });

  @override
  Widget build(BuildContext context) {
    if (days.isEmpty) {
      return const SizedBox(
        height: 180,
        child: Center(
          child: Text(
            'Import transactions to generate your 14-day forecast.',
            style: TextStyle(color: PaysenceTheme.muted),
          ),
        ),
      );
    }

    return SizedBox(
      height: 195,
      width: double.infinity,
      child: CustomPaint(
        painter: _ForecastPainter(days: days, safetyThreshold: safetyThreshold),
      ),
    );
  }
}

class _ForecastPainter extends CustomPainter {
  final List<Map<String, dynamic>> days;
  final double safetyThreshold;

  _ForecastPainter({required this.days, required this.safetyThreshold});

  @override
  void paint(Canvas canvas, Size size) {
    const leftPad = 46.0;
    const rightPad = 12.0;
    const topPad = 14.0;
    const bottomPad = 26.0;

    final chartW = size.width - leftPad - rightPad;
    final chartH = size.height - topPad - bottomPad;
    if (chartW <= 0 || chartH <= 0) return;

    final balances = days.map((d) => (d['predicted_balance'] as num).toDouble()).toList();
    final lows = days.map((d) => (d['balance_low'] as num).toDouble()).toList();
    final highs = days.map((d) => (d['balance_high'] as num).toDouble()).toList();

    double minVal = math.min(lows.reduce(math.min), safetyThreshold);
    double maxVal = math.max(highs.reduce(math.max), safetyThreshold);
    if ((maxVal - minVal).abs() < 1.0) {
      minVal -= 10;
      maxVal += 10;
    } else {
      final pad = (maxVal - minVal) * 0.12;
      minVal -= pad;
      maxVal += pad;
    }

    double xFor(int idx) => leftPad + (days.length == 1 ? chartW / 2 : (idx / (days.length - 1)) * chartW);
    double yFor(double v) => topPad + chartH - ((v - minVal) / (maxVal - minVal)) * chartH;

    // Subtle horizontal gridlines + Y labels
    final gridPaint = Paint()
      ..color = PaysenceTheme.cardBorder
      ..strokeWidth = 1;
    final labelStyle = const TextStyle(color: PaysenceTheme.muted, fontSize: 10, fontWeight: FontWeight.w500);

    for (int i = 0; i <= 3; i++) {
      final frac = i / 3.0;
      final val = minVal + (maxVal - minVal) * (1 - frac);
      final y = topPad + chartH * frac;
      canvas.drawLine(Offset(leftPad, y), Offset(leftPad + chartW, y), gridPaint);
      final tp = TextPainter(
        text: TextSpan(text: '\$${val.toStringAsFixed(0)}', style: labelStyle),
        textDirection: TextDirection.ltr,
      )..layout();
      tp.paint(canvas, Offset(leftPad - tp.width - 6, y - tp.height / 2));
    }

    // Prediction range band
    final bandPath = Path();
    for (int i = 0; i < days.length; i++) {
      final x = xFor(i);
      final y = yFor(highs[i]);
      if (i == 0) {
        bandPath.moveTo(x, y);
      } else {
        bandPath.lineTo(x, y);
      }
    }
    for (int i = days.length - 1; i >= 0; i--) {
      bandPath.lineTo(xFor(i), yFor(lows[i]));
    }
    bandPath.close();

    final bandPaint = Paint()
      ..color = PaysenceTheme.emerald.withValues(alpha: 0.14)
      ..style = PaintingStyle.fill;
    canvas.drawPath(bandPath, bandPaint);

    // Safety threshold dashed line
    final safetyY = yFor(safetyThreshold);
    final safetyPaint = Paint()
      ..color = PaysenceTheme.gold
      ..strokeWidth = 1.4;
    const dashW = 5.0;
    const gapW = 4.0;
    double curX = leftPad;
    while (curX < leftPad + chartW) {
      canvas.drawLine(
        Offset(curX, safetyY),
        Offset(math.min(curX + dashW, leftPad + chartW), safetyY),
        safetyPaint,
      );
      curX += dashW + gapW;
    }

    // Main predicted balance line
    final linePath = Path();
    for (int i = 0; i < days.length; i++) {
      final p = Offset(xFor(i), yFor(balances[i]));
      if (i == 0) {
        linePath.moveTo(p.dx, p.dy);
      } else {
        linePath.lineTo(p.dx, p.dy);
      }
    }
    final linePaint = Paint()
      ..color = PaysenceTheme.forest
      ..strokeWidth = 2.6
      ..strokeCap = StrokeCap.round
      ..strokeJoin = StrokeJoin.round
      ..style = PaintingStyle.stroke;
    canvas.drawPath(linePath, linePaint);

    // Highlight dots (start, end, and any dip below safety)
    for (int i = 0; i < days.length; i++) {
      final isBelow = balances[i] < safetyThreshold;
      if (i == 0 || i == days.length - 1 || isBelow) {
        final center = Offset(xFor(i), yFor(balances[i]));
        canvas.drawCircle(
          center,
          isBelow ? 4.5 : 3.5,
          Paint()..color = isBelow ? PaysenceTheme.danger : PaysenceTheme.emerald,
        );
        canvas.drawCircle(center, 1.8, Paint()..color = Colors.white);
      }
    }

    // X-axis date labels (Day 1, Day 7, Day 14)
    final indices = {0, (days.length - 1) ~/ 2, days.length - 1};
    for (final idx in indices) {
      final rawDate = (days[idx]['date'] as String).substring(5); // MM-DD
      final tp = TextPainter(
        text: TextSpan(text: rawDate, style: labelStyle),
        textDirection: TextDirection.ltr,
      )..layout();
      final x = (xFor(idx) - tp.width / 2).clamp(leftPad, leftPad + chartW - tp.width);
      tp.paint(canvas, Offset(x, topPad + chartH + 8));
    }
  }

  @override
  bool shouldRepaint(covariant _ForecastPainter oldDelegate) =>
      oldDelegate.days != days || oldDelegate.safetyThreshold != safetyThreshold;
}
