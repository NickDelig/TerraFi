export interface SmartSwapPrediction {
  swap_id: "fashion" | "energy";
  acceptance_probability: number;
  predicted_acceptance: boolean;
  classification_threshold: number;
  recommendation_status: string;
}

export interface SmartSwapPredictionResponse {
  customer_id: string;
  data_source: string;
  transaction_count: number;
  model_name: string;
  predictions: SmartSwapPrediction[];
}

const ML_API_URL = import.meta.env.VITE_TERRAFI_ML_API_URL || "http://127.0.0.1:8000";

export async function fetchSmartSwapPredictions(): Promise<SmartSwapPredictionResponse> {
  const response = await fetch(`${ML_API_URL}/predict-all`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
  });

  if (!response.ok) {
    throw new Error(`ML API request failed: HTTP ${response.status}`);
  }

  return response.json() as Promise<SmartSwapPredictionResponse>;
}
