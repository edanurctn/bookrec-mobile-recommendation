import 'package:flutter/material.dart';
import 'package:cached_network_image/cached_network_image.dart';
import '../models/book.dart';
import '../services/api_service.dart';
import 'book_detail_screen.dart';

class ForYouScreen extends StatefulWidget {
  const ForYouScreen({super.key});

  @override
  State<ForYouScreen> createState() => _ForYouScreenState();
}

class _ForYouScreenState extends State<ForYouScreen> {
  final ApiService api = ApiService();
  final int userId = 999;

  bool loading = true;
  List<Book> recs = [];

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    setState(() => loading = true);
    recs = await api.getForYou(userId, n: 20);
    setState(() => loading = false);
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text("For You")),
      body: loading
          ? const Center(child: CircularProgressIndicator())
          : RefreshIndicator(
              onRefresh: _load,
              child: ListView.separated(
                physics: const AlwaysScrollableScrollPhysics(),
                itemCount: recs.length,
                separatorBuilder: (_, __) => const Divider(height: 1),
                itemBuilder: (context, i) {
                  final b = recs[i];
                  return ListTile(
                    leading: (b.smallImageUrl != null && b.smallImageUrl!.isNotEmpty)
                        ? CachedNetworkImage(
                            imageUrl: b.smallImageUrl!,
                            width: 45,
                            height: 60,
                            fit: BoxFit.cover,
                            errorWidget: (_, __, ___) => const Icon(Icons.book),
                          )
                        : const Icon(Icons.book),
                    title: Text(b.title ?? "-"),
                    subtitle: Text(b.authors ?? ""),
                    trailing: Text(b.averageRating?.toStringAsFixed(2) ?? "-"),
                    onTap: () {
                      Navigator.push(
                        context,
                        MaterialPageRoute(
                          builder: (_) => BookDetailScreen(bookId: b.bookId),
                        ),
                      );
                    },
                  );
                },
              ),
            ),
    );
  }
}
