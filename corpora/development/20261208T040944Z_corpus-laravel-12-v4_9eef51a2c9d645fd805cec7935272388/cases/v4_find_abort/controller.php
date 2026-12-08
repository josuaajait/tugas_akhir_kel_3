<?php

namespace App\Http\Controllers;

use App\Models\Book;
use Illuminate\Http\Request;

class BookController extends Controller
{
    public function index()
    {
        return response()->json(['data' => Book::all()], 200);
    }

    public function store(Request $request)
    {
        $data = $request->validate([
            'title' => ['required', 'string', 'max:80'],
            'pages' => ['required', 'integer', 'min:1', 'max:5000'],
        ]);
        $book = Book::create($data);

        return response()->json(['data' => $book], 201);
    }

    public function show(string $id)
    {
        $book = Book::find($id);
        if (! $book) {
            abort(404);
        }

        return response()->json(['data' => $book], 200);
    }

    public function update(Request $request, string $id)
    {
        $book = Book::findOrFail($id);
        $data = $request->validate([
            'title' => ['required', 'string', 'max:80'],
            'pages' => ['required', 'integer', 'min:1', 'max:5000'],
        ]);
        $book->update($data);

        return response()->json(['data' => $book->fresh()], 200);
    }

    public function destroy(string $id)
    {
        Book::findOrFail($id)->delete();

        return response()->noContent();
    }
}
