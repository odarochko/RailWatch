/** Load one versioned RailWatch data pack from Vite's public directory. */
export async function loadInspectorReport(
  base = new URL(import.meta.env.BASE_URL + 'data/sekeroba/', document.baseURI),
) {
  async function read(file) {
    const url = new URL(file, base);
    const response = await fetch(url);
    if (!response.ok) {
      throw new Error(`RailWatch data could not load ${file} (HTTP ${response.status})`);
    }
    return response.json();
  }

  const manifest = await read('manifest.json');
  if (manifest.schema_version !== 1) {
    throw new Error(`Unsupported RailWatch data version ${manifest.schema_version}`);
  }
  const files = manifest.files;
  const [regionalRail, shaking, localRoute, segments, samples, evidence] = await Promise.all([
    read(files.rail), read(files.shaking), read(files.route),
    read(files.segments), read(files.samples), read(files.evidence),
  ]);

  return {
    manifest, regionalRail, shaking, localRoute, segments, samples, evidence,
    imageUrl: new URL(manifest.imagery.file, base).href,
    regionalPreviewUrl: new URL(files.regional_preview, base).href,
    loadFieldComparison: () => read(files.field_comparison),
  };
}
