<?php

namespace App\Http\Controllers;

use Illuminate\Http\Request;
use App\Models\Product;

class ProductController extends Controller
{
    public function index()
    {
        $products = Product::all();
        return response()->json(['data' => $products], 200);
    }

    public function store(Request $request)
    {
        $validatedData = $request->validate([
            'product_name' => 'required|string|max:40',
            'supplier_id' => 'nullable|integer|min:1',
            'category_id' => 'nullable|integer|min:1',
            'quantity_per_unit' => 'nullable|string|max:20',
            'unit_price' => 'nullable|numeric|decimal:0,4|min:0',
            'units_in_stock' => 'nullable|integer|min:0|max:32767',
            'units_on_order' => 'nullable|integer|min:0|max:32767',
            'reorder_level' => 'nullable|integer|min:0|max:32767',
            'discontinued' => 'sometimes|boolean',
        ]);

        $product = Product::create($validatedData);
        return response()->json(['data' => $product], 201);
    }

    public function show(string $id)
    {
        $product = Product::find($id);
        if (!$product) {
            return response()->json(['error' => 'Product not found'], 404);
        }
        return response()->json(['data' => $product], 200);
    }

    public function update(Request $request, string $id)
    {
        $product = Product::find($id);
        if (!$product) {
            return response()->json(['error' => 'Product not found'], 404);
        }

        $validatedData = $request->validate([
            'product_name' => 'required|string|max:40',
            'supplier_id' => 'nullable|integer|min:1',
            'category_id' => 'nullable|integer|min:1',
            'quantity_per_unit' => 'nullable|string|max:20',
            'unit_price' => 'nullable|numeric|decimal:0,4|min:0',
            'units_in_stock' => 'nullable|integer|min:0|max:32767',
            'units_on_order' => 'nullable|integer|min:0|max:32767',
            'reorder_level' => 'nullable|integer|min:0|max:32767',
            'discontinued' => 'sometimes|boolean',
        ]);

        $product->update($validatedData);
        return response()->json(['data' => $product], 200);
    }

    public function destroy(string $id)
    {
        $product = Product::find($id);
        if (!$product) {
            return response()->json(['error' => 'Product not found'], 404);
        }
        $product->delete();
        return response()->json([], 204);
    }
}