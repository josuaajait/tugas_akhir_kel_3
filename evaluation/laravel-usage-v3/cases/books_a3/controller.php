<?php

namespace App\Http\Controllers;

use Illuminate\Http\Request;
use App\Models\Book;

class BookController extends Controller
{
    public function index()
    {
        $books = Book::all();
        return response()->json(['data' => $books], 200);
    }

    public function store(Request $request)
    {
        $validatedData = $request->validate([
            'title' => ['required', 'string'],
            'page_count' => ['required', 'integer'],
        ]);

        $book = Book::create($validatedData);

        return response()->json(['data' => $book], 201);
    }

    public function show(string $id)
    {
        $book = Book::findOrFail($id);

        return response()->json(['data' => $book], 200);
    }

    public function update(Request $request, string $id)
    {
        $book = Book::findOrFail($id);

        $validatedData = $request->validate([
            'title' => ['required', 'string'],
            'page_count' => ['required', 'integer'],
        ]);

        $book->update($validatedData);

        return response()->json(['data' => $book], 200);
    }

    public function destroy(string $id)
    {
        $book = Book::findOrFail($id);

        $book->delete();

        return response()->json([], 204);
    }
}
