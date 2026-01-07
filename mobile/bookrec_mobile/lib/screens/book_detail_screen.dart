import 'package:flutter/material.dart';
import 'package:cached_network_image/cached_network_image.dart';
import '../models/book.dart';
import '../services/api_service.dart';

class BookDetailScreen extends StatefulWidget {
  final int bookId;
  const BookDetailScreen({super.key, required this.bookId});

  @override
  State<BookDetailScreen> createState() => _BookDetailScreenState();
}

class _BookDetailScreenState extends State<BookDetailScreen> {
  final ApiService api = ApiService();

  bool loading = true;
  Book? book;

  int selectedRating = 5;
  bool saving = false;
  final int userId = 999;

  List<Book> similarBooks = [];
  bool loadingSimilar = false;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    setState(() {
      loading = true;
      loadingSimilar = true;
    });

    try {
      final b = await api.getBookDetail(widget.bookId);
      final sims = await api.getSimilarBooks(widget.bookId, n: 10);

      if (!mounted) return;
      setState(() {
        book = b;
        similarBooks = sims;
        loading = false;
        loadingSimilar = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        loading = false;
        loadingSimilar = false;
      });
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text("Hata: $e")),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text("Detay")),
      body: loading
          ? const Center(child: CircularProgressIndicator())
          : book == null
              ? const Center(child: Text("Kitap bulunamadı"))
              : SingleChildScrollView(
                  child: Padding(
                    padding: const EdgeInsets.all(16),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        // --- ÜST: Kapak + Bilgi ---
                        Row(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            if (book!.imageUrl != null && book!.imageUrl!.isNotEmpty)
                              CachedNetworkImage(
                                imageUrl: book!.imageUrl!,
                                width: 110,
                                height: 160,
                                fit: BoxFit.cover,
                                errorWidget: (_, __, ___) => const Icon(Icons.book, size: 64),
                              )
                            else
                              const Icon(Icons.book, size: 64),
                            const SizedBox(width: 16),
                            Expanded(
                              child: Column(
                                crossAxisAlignment: CrossAxisAlignment.start,
                                children: [
                                  Text(book!.title ?? "-", style: Theme.of(context).textTheme.titleLarge),
                                  const SizedBox(height: 8),
                                  Text(book!.authors ?? "-", style: Theme.of(context).textTheme.titleMedium),
                                  const SizedBox(height: 12),
                                  Text("⭐ Ortalama: ${book!.averageRating?.toStringAsFixed(2) ?? "-"}"),
                                  Text("👥 Oy sayısı: ${book!.ratingsCount ?? "-"}"),
                                  Text("📅 Yıl: ${book!.originalPublicationYear ?? "-"}"),
                                  Text("🌐 Dil: ${book!.languageCode ?? "-"}"),
                                ],
                              ),
                            ),
                          ],
                        ),

                        const SizedBox(height: 32),

                        // --- Puan Ver ---
                        Text("Puan ver", style: Theme.of(context).textTheme.titleMedium),
                        const SizedBox(height: 8),
                        Row(
                          children: [
                            DropdownButton<int>(
                              value: selectedRating,
                              items: [1, 2, 3, 4, 5]
                                  .map((v) => DropdownMenuItem(value: v, child: Text("$v")))
                                  .toList(),
                              onChanged: saving
                                  ? null
                                  : (v) {
                                      if (v != null) setState(() => selectedRating = v);
                                    },
                            ),
                            const SizedBox(width: 16),
                            ElevatedButton(
                              onPressed: saving
                                  ? null
                                  : () async {
                                      setState(() => saving = true);
                                      try {
                                        await api.addRating(
                                          userId: userId,
                                          bookId: widget.bookId,
                                          rating: selectedRating,
                                        );
                                        if (mounted) {
                                          ScaffoldMessenger.of(context).showSnackBar(
                                            const SnackBar(content: Text("Puan kaydedildi ✅")),
                                          );
                                        }
                                      } catch (e) {
                                        if (mounted) {
                                          ScaffoldMessenger.of(context).showSnackBar(
                                            SnackBar(content: Text("Hata: $e")),
                                          );
                                        }
                                      } finally {
                                        if (mounted) setState(() => saving = false);
                                      }
                                    },
                              child: saving
                                  ? const SizedBox(
                                      width: 16,
                                      height: 16,
                                      child: CircularProgressIndicator(strokeWidth: 2),
                                    )
                                  : const Text("Kaydet"),
                            ),
                          ],
                        ),

                        const SizedBox(height: 24),

                        // --- Benzer Kitaplar ---
                        Text("Benzer Kitaplar", style: Theme.of(context).textTheme.titleMedium),
                        const SizedBox(height: 8),

                        if (loadingSimilar)
                          const Center(child: CircularProgressIndicator())
                        else if (similarBooks.isEmpty)
                          const Text("Benzer kitap bulunamadı.")
                        else
                          SizedBox(
                            height: 240,
                            child: ListView.separated(
                              scrollDirection: Axis.horizontal,
                              itemCount: similarBooks.length,
                              separatorBuilder: (_, __) => const SizedBox(width: 12),
                              itemBuilder: (context, i) {
                                final b = similarBooks[i];
                                return InkWell(
                                  onTap: () {
                                    Navigator.push(
                                      context,
                                      MaterialPageRoute(
                                        builder: (_) => BookDetailScreen(bookId: b.bookId),
                                      ),
                                    );
                                  },
                                  child: SizedBox(
                                    width: 120,
                                    child: Column(
                                      crossAxisAlignment: CrossAxisAlignment.start,
                                      children: [
                                        ClipRRect(
                                          borderRadius: BorderRadius.circular(12),
                                          child: (b.smallImageUrl != null && b.smallImageUrl!.isNotEmpty)
                                              ? CachedNetworkImage(
                                                  imageUrl: b.smallImageUrl!,
                                                  width: 120,
                                                  height: 160,
                                                  fit: BoxFit.cover,
                                                  errorWidget: (_, __, ___) => Container(
                                                    width: 120,
                                                    height: 160,
                                                    alignment: Alignment.center,
                                                    child: const Icon(Icons.book),
                                                  ),
                                                )
                                              : Container(
                                                  width: 120,
                                                  height: 160,
                                                  alignment: Alignment.center,
                                                  child: const Icon(Icons.book),
                                                ),
                                        ),
                                        Text(
                                            b.title ?? "-",
                                            maxLines: 2,
                                            overflow: TextOverflow.ellipsis,
                                            style: Theme.of(context).textTheme.bodyMedium,
                                            ),
                                            const SizedBox(height: 4),
                                            Text(
                                                b.authors ?? "",
                                                maxLines: 1,
                                                overflow: TextOverflow.ellipsis,
                                                style: Theme.of(context).textTheme.bodySmall,
                                                ),
                                      ],
                                    ),
                                  ),
                                );
                              },
                            ),
                          ),
                      ],
                    ),
                  ),
                ),
    );
  }
}
