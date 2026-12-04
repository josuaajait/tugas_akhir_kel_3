<?php

namespace App\Http\Controllers;

use Illuminate\Http\Request;
use App\Models\Note;

class NoteController extends Controller
{
    public function index()
    {
        $notes = Note::all();
        return response()->json(['data' => $notes], 200);
    }

    public function store(Request $request)
    {
        $validatedData = $request->validate([
            'title' => ['required', 'string', 'min:1', 'max:100'],
            'content' => ['required', 'string', 'min:1', 'max:256'],
            'priority' => ['required', 'integer', 'min:1', 'max:5'],
        ]);

        $note = Note::create($validatedData);

        return response()->json(['data' => $note], 201);
    }

    public function show(string $id)
    {
        $note = Note::find($id);

        if (!$note) {
            return response()->json(['error' => 'Note not found'], 404);
        }

        return response()->json(['data' => $note], 200);
    }

    public function update(Request $request, string $id)
    {
        $note = Note::find($id);

        if (!$note) {
            return response()->json(['error' => 'Note not found'], 404);
        }

        $validatedData = $request->validate([
            'title' => ['required', 'string', 'min:1', 'max:100'],
            'content' => ['required', 'string', 'min:1', 'max:256'],
            'priority' => ['required', 'integer', 'min:1', 'max:5'],
        ]);

        $note->update($validatedData);

        return response()->json(['data' => $note], 200);
    }

    public function destroy(string $id)
    {
        $note = Note::find($id);

        if (!$note) {
            return response()->json(['error' => 'Note not found'], 404);
        }

        $note->delete();

        return response()->json([], 204);
    }
}
