import 'package:dio/dio.dart';
import '../models/book.dart';

class ApiService {
  // Android Emulator için bilgisayar localhost'u:
  static const String baseUrl = "http://10.0.2.2:8000";

  late final Dio _dio;

  ApiService() {
    _dio = Dio(BaseOptions(
      baseUrl: baseUrl,
      connectTimeout: const Duration(seconds: 10),
      receiveTimeout: const Duration(seconds: 20),
    ));
  }

  Future<List<Book>> getBooks({int page = 1, int pageSize = 20}) async {
    final res = await _dio.get("/books", queryParameters: {
      "page": page,
      "page_size": pageSize,
    });

    final data = (res.data as List).cast<Map<String, dynamic>>();
    return data.map(Book.fromJson).toList();
  }

  Future<List<Book>> searchBooks(String query, {int page = 1, int pageSize = 20}) async {
    final res = await _dio.get("/books/search", queryParameters: {
      "query": query,
      "page": page,
      "page_size": pageSize,
    });

    final data = (res.data as List).cast<Map<String, dynamic>>();
    return data.map(Book.fromJson).toList();
  }

  Future<Book> getBookDetail(int bookId) async {
    final res = await _dio.get("/books/$bookId");
    return Book.fromJson(res.data as Map<String, dynamic>);
  }
  Future<List<Book>> getSimilarBooks(int bookId, {int n = 10}) async {
  final res = await _dio.get("/recommendations/book/$bookId", queryParameters: {
    "n": n,
  });
  final data = (res.data as List).cast<Map<String, dynamic>>();
  return data.map(Book.fromJson).toList();
}
  Future<List<Book>> getForYou(int userId, {int n = 15}) async {
  final res = await _dio.get("/recommendations/user/$userId", queryParameters: {"n": n});
  final data = (res.data as List).cast<Map<String, dynamic>>();
  return data.map(Book.fromJson).toList();
}


  // ✅ Rating ekleme
  Future<void> addRating({
    required int userId,
    required int bookId,
    required int rating,
  }) async {
    await _dio.post("/ratings", data: {
      "user_id": userId,
      "book_id": bookId,
      "rating": rating,
    });
  }
}
    