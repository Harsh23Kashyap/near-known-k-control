// Loads public/data.json, which build/project_data.py writes from validated results only.
export interface Scene {
  seed: number;
  source: string;
  arrays: string;
  angles_deg: number[][];
  nrmse: Record<string, number>;
  emac_status: string;
  maps: { truth: number[]; samples: number[]; fill: Record<string, number[]>; error: Record<string, number[]> };
}

export interface StudyData {
  schema: number;
  package_version: string;
  data_sha256: string;
  claims: { id: string; text: string; label: string; display_values: string[] }[];
  grid: { size: number; observed: number[]; source: string };
  methods: { key: string; name: string }[];
  map_methods: string[];
  map_scale: { fill: number; error: number; unit: string };
  example_seed: number;
  validation: { file: string; label: string; passed: boolean };
  scenes: Scene[];
}

export async function loadData(): Promise<StudyData> {
  const res = await fetch(new URL("data.json", document.baseURI), { cache: "no-store" });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  let data: StudyData;
  try {
    data = (await res.json()) as StudyData;
  } catch {
    throw new Error("the file is not valid JSON");
  }
  if (data.schema !== 1 || !Array.isArray(data.claims) || !Array.isArray(data.scenes) || data.scenes.length === 0 || !data.grid) {
    throw new Error("unexpected data shape");
  }
  return data;
}
