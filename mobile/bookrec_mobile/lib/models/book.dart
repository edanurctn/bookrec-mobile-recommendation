class Book {
  final int bookId;
  final String? title;
  final String? authors;
  final double? averageRating;
  final int? ratingsCount;
  final String? imageUrl;
  final String? smallImageUrl;
  final String? languageCode;
  final int? originalPublicationYear;

  Book({
    required this.bookId,
    this.title,
    this.authors,
    this.averageRating,
    this.ratingsCount,
    this.imageUrl,
    this.smallImageUrl,
    this.languageCode,
    this.originalPublicationYear,
  });

  factory Book.fromJson(Map<String, dynamic> json) {
    return Book(
      bookId: json['book_id'] as int,
      title: json['title'] as String?,
      authors: json['authors'] as String?,
      averageRating: (json['average_rating'] as num?)?.toDouble(),
      ratingsCount: (json['ratings_count'] as num?)?.toInt(),
      imageUrl: json['image_url'] as String?,
      smallImageUrl: json['small_image_url'] as String?,
      languageCode: json['language_code'] as String?,
      originalPublicationYear: (json['original_publication_year'] as num?)?.toInt(),
    );
  }
}
