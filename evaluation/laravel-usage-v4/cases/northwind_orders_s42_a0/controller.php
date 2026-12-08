<?php

namespace App\Http\Controllers;

use Illuminate\Http\Request;
use App\Models\Order;

class OrderController extends Controller
{
    public function index()
    {
        $orders = Order::all();
        return response()->json(['data' => $orders], 200);
    }

    public function store(Request $request)
    {
        $validatedData = $request->validate([
            'customer_code' => 'required|string|min:5|max:5',
            'employee_id' => 'nullable|integer|min:1',
            'order_date' => 'nullable|date_format:Y-m-d',
            'required_date' => 'nullable|date_format:Y-m-d',
            'shipped_date' => 'nullable|date_format:Y-m-d',
            'ship_via' => 'nullable|integer|min:1',
            'freight' => 'nullable|numeric|decimal:0,4|min:0',
            'ship_name' => 'nullable|string|max:40',
            'ship_address' => 'nullable|string|max:60',
            'ship_city' => 'nullable|string|max:15',
            'ship_region' => 'nullable|string|max:15',
            'ship_postal_code' => 'nullable|string|max:10',
            'ship_country' => 'nullable|string|max:15',
        ]);

        $order = Order::create($validatedData);
        return response()->json(['data' => $order], 201);
    }

    public function show(string $id)
    {
        $order = Order::find($id);
        if (!$order) {
            return response()->json(['error' => 'Order not found'], 404);
        }
        return response()->json(['data' => $order], 200);
    }

    public function update(Request $request, string $id)
    {
        $order = Order::find($id);
        if (!$order) {
            return response()->json(['error' => 'Order not found'], 404);
        }

        $validatedData = $request->validate([
            'customer_code' => 'required|string|min:5|max:5',
            'employee_id' => 'nullable|integer|min:1',
            'order_date' => 'nullable|date_format:Y-m-d',
            'required_date' => 'nullable|date_format:Y-m-d',
            'shipped_date' => 'nullable|date_format:Y-m-d',
            'ship_via' => 'nullable|integer|min:1',
            'freight' => 'nullable|numeric|decimal:0,4|min:0',
            'ship_name' => 'nullable|string|max:40',
            'ship_address' => 'nullable|string|max:60',
            'ship_city' => 'nullable|string|max:15',
            'ship_region' => 'nullable|string|max:15',
            'ship_postal_code' => 'nullable|string|max:10',
            'ship_country' => 'nullable|string|max:15',
        ]);

        $order->update($validatedData);
        return response()->json(['data' => $order], 200);
    }

    public function destroy(string $id)
    {
        $order = Order::find($id);
        if (!$order) {
            return response()->json(['error' => 'Order not found'], 404);
        }
        $order->delete();
        return response('', 204);
    }
}