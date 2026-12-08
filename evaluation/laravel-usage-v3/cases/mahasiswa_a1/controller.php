<?php

namespace App\Http\Controllers;

use Illuminate\Http\Request;
use App\Models\Mahasiswa;

class MahasiswaController extends Controller
{
    public function index()
    {
        $mahasiswas = Mahasiswa::all();
        return response()->json(['data' => $mahasiswas], 200);
    }

    public function store(Request $request)
    {
        $validatedData = $request->validate([
            'nama' => 'required|string',
            'nim' => 'required|string|unique:mahasiswas,nim'
        ]);

        $mahasiswa = Mahasiswa::create($validatedData);

        return response()->json(['data' => $mahasiswa], 201);
    }

    public function show(string $id)
    {
        $mahasiswa = Mahasiswa::find($id);

        if (!$mahasiswa) {
            return response()->json(['error' => 'Record not found'], 404);
        }

        return response()->json(['data' => $mahasiswa], 200);
    }

    public function update(Request $request, string $id)
    {
        $mahasiswa = Mahasiswa::find($id);

        if (!$mahasiswa) {
            return response()->json(['error' => 'Record not found'], 404);
        }

        $validatedData = $request->validate([
            'nama' => 'required|string',
            'nim' => 'required|string|unique:mahasiswas,nim,' . $id
        ]);

        $mahasiswa->update($validatedData);

        return response()->json(['data' => $mahasiswa], 200);
    }

    public function destroy(string $id)
    {
        $mahasiswa = Mahasiswa::find($id);

        if (!$mahasiswa) {
            return response()->json(['error' => 'Record not found'], 404);
        }

        $mahasiswa->delete();

        return response()->json([], 204);
    }
}
