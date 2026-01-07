import 'package:flutter/material.dart';
import 'package:cached_network_image/cached_network_image.dart';

import '../models/book.dart';
import '../services/api_service.dart';
import 'book_detail_screen.dart';

class BookListScreen extends StatefulWidget {
  const BookListScreen({super.key});

  @override
  State<BookListScreen> createState() => _BookListScreenState();
}

class _BookListScreenState extends State<BookListScreen> {
  final ApiService api = ApiService();
  final TextEditingController searchCtrl = TextEditingController();

  bool loading = true;
  bool searching = false;
  String lastQuery = "";
  int page = 1;

  List<Book> books = [];

  @override
  void initState() {
    super.initState();
    _loadInitial();
  }

  Future<void> _loadInitial() async {
    setState(() { loading = true; searching = false; page = 1; });
    books = await api.getBooks(page: 1, pageSize: 20);
    setState(() { loading = false; });
  }

  Future<void> _search(String q) async {
    if (q.trim().length < 2) return;
    setState(() { loading = true; searching = true; page = 1; lastQuery = q.trim(); });
    books = await api.searchBooks(lastQuery, page: 1, pageSize: 20);
    setState(() { loading = false; });
  }

  Future<void> _loadMore() async {
    if (loading) return;
    setState(() { loading = true; });

    final nextPage = page + 1;
    final newItems = searching
        ? await api.searchBooks(lastQuery, page: nextPage, pageSize: 20)
        : await api.getBooks(page: nextPage, pageSize: 20);

    books.addAll(newItems);
    page = nextPage;

    setState(() { loading = false; });
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text("BookRec")),
      body: Column(
        children: [
          Padding(
            padding: const EdgeInsets.all(12),
            child: Row(
              children: [
                Expanded(
                  child: TextField(
                    controller: searchCtrl,
                    decoration: const InputDecoration(
                      hintText: "Kitap / yazar ara (örn: harry)",
                      border: OutlineInputBorder(),
                    ),
                    onSubmitted: _search,
                  ),
                ),
                const SizedBox(width: 8),
                IconButton(
                  icon: const Icon(Icons.search),
                  onPressed: () => _search(searchCtrl.text),
                ),
                IconButton(
                  icon: const Icon(Icons.clear),
                  onPressed: () {
                    searchCtrl.clear();
                    _loadInitial();
                  },
                ),
              ],
            ),
          ),
          Expanded(
            child: loading && books.isEmpty
                ? const Center(child: CircularProgressIndicator())
                : NotificationListener<ScrollNotification>(
                    onNotification: (n) {
                      if (n.metrics.pixels >= n.metrics.maxScrollExtent - 200 && !loading) {
                        _loadMore();
                      }
                      return false;
                    },
                    child: ListView.separated(
                      itemCount: books.length,
                      separatorBuilder: (_, __) => const Divider(height: 1),
                      itemBuilder: (context, i) {
                        final b = books[i];
                        return ListTile(
                          leading: (b.smallImageUrl != null && b.smallImageUrl!.isNotEmpty)
                              ? CachedNetworkImage(
                                  imageUrl: b.smallImageUrl!,
                                  width: 45,
                                  height: 60,
                                  fit: BoxFit.cover,
                                  placeholder: (_, __) => const SizedBox(
                                    width: 45, height: 60,
                                    child: Center(child: CircularProgressIndicator(strokeWidth: 2)),
                                  ),
                                  errorWidget: (_, __, ___) => const Icon(Icons.book),
                                )
                              : const Icon(Icons.book),
                          title: Text(b.title ?? "Başlık yok"),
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
          ),
          if (loading && books.isNotEmpty)
            const Padding(
              padding: EdgeInsets.all(12),
              child: CircularProgressIndicator(),
            ),
        ],
      ),
    );
  }
}
