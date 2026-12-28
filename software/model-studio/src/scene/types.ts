export type ObjectKind =
  | 'box'
  | 'plane'
  | 'sphere'
  | 'cylinder'
  | 'cone'
  | 'torus'
  | 'curve';

export type StudioMode = 'object' | 'edit' | 'curve';
export type ViewportShading = 'solid' | 'wireframe' | 'rendered';
export type TransformTool = 'translate' | 'rotate' | 'scale';

export interface Vec3 {
  x: number;
  y: number;
  z: number;
}

export interface StudioMaterial {
  color: string;
  metalness: number;
  roughness: number;
  emissive: string;
}

export interface StudioModifier {
  id: string;
  type: 'mirror' | 'subdivide' | 'array' | 'bevel';
  enabled: boolean;
  value: number;
}

export interface StudioObject {
  id: string;
  name: string;
  kind: ObjectKind;
  position: Vec3;
  rotation: Vec3;
  scale: Vec3;
  params: {
    width?: number;
    height?: number;
    depth?: number;
    radius?: number;
    segments?: number;
    tubeRadius?: number;
    points?: Vec3[];
  };
  material: StudioMaterial;
  modifiers: StudioModifier[];
  visible: boolean;
  locked: boolean;
  scriptOwner?: string;
}

export interface StudioSceneState {
  objects: StudioObject[];
  selectedId: string | null;
  mode: StudioMode;
  shading: ViewportShading;
  tool: TransformTool;
  showGrid: boolean;
  showAxes: boolean;
  scripts: Record<string, string>;
  activeScript: string;
}

export const DEFAULT_MATERIAL: StudioMaterial = {
  color: '#6b8cae',
  metalness: 0.1,
  roughness: 0.55,
  emissive: '#000000',
};

export const DEFAULT_SCRIPTS: Record<string, string> = {
  'main.py': `from studio import scene, mesh, curve
import body
import details

body.build()
details.build()
`,
  'body.py': `from studio import mesh

def build():
    mesh.create_box(
        name="Counter_Base",
        object_id="sample_counter_base",
        dimensions=(2.4, 0.95, 0.7),
        position=(0.0, 0.475, 0.0),
        color="#7c5333",
    )
`,
  'details.py': `from studio import mesh, curve

def build():
    mesh.create_box(
        name="Counter_Top",
        object_id="sample_counter_top",
        dimensions=(2.55, 0.08, 0.82),
        position=(0.0, 0.99, 0.0),
        color="#e5e7eb",
    )
    curve.create_bezier(
        name="Rail_Trim",
        object_id="sample_rail_trim",
        points=[(-1.1, 1.08, 0.35), (0.0, 1.22, 0.35), (1.1, 1.08, 0.35)],
        radius=0.025,
        color="#d4a656",
    )
`,
};
