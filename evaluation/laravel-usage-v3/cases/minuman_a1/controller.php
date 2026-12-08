<?php

namespace App\Http\Controllers;

use Illuminate\Http\Request;
use App\Models\Minuman;

class MinumanController extends Controller
{
    public function index()
    {
        $minumans = Minuman::all();
        return response()->json(['data' => $minumans], 200);
    }

    public function store(Request $request)
    {
        $validatedData = $request->validate([
            'nama' => 'required|string',
            'harga' => 'required|numeric',
        ]);

        $minuman = Minuman::create($validatedData);

        return response()->json(['data' => $minuman], 201);
    }

    public function show(string $id)
    {
        $minuman = Minuman::find($id);

        if (!$minuman) {
            return response()->json(['error' => 'Minuman not found'], 404);
        }

        return response()->json(['data' => $minuman], 200);
    }

    public function update(Request $request, string $id)
    {
        $minuman = Minuman::find($id);

        if (!$minuman) {
            return response()->json(['error' => 'Minuman not found'], 404);
        }

        $validatedData = $request->validate([
            'nama' => 'required|string',
            'harga' => 'required|numeric',
        ]);

        $minuman->update($validatedData);

        return response()->json(['data' => $minuman], 200);
    }

    public function destroy(string $id)
    {
        $minuman = Minuman::find($id);

        if (!$minuman) {
            return response()->json(['error' => 'Minuman not found'], 404);
        }

        $minuman->delete();

        return response()->json([], 204);
    }
}
