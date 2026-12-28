import * as THREE from 'three';
import type { StudioObject } from '../scene/types';

export function buildGeometry(obj: StudioObject): THREE.BufferGeometry {
  const p = obj.params;
  switch (obj.kind) {
    case 'plane':
      return new THREE.PlaneGeometry(p.width ?? 2, p.depth ?? 2, p.segments ?? 4, p.segments ?? 4);
    case 'sphere':
      return new THREE.SphereGeometry(p.radius ?? 0.55, p.segments ?? 24, Math.max(12, Math.floor((p.segments ?? 24) * 0.75)));
    case 'cylinder':
      return new THREE.CylinderGeometry(p.radius ?? 0.45, p.radius ?? 0.45, p.height ?? 1.2, p.segments ?? 24);
    case 'cone':
      return new THREE.ConeGeometry(p.radius ?? 0.5, p.height ?? 1.2, p.segments ?? 24);
    case 'torus':
      return new THREE.TorusGeometry(p.radius ?? 0.65, p.tubeRadius ?? 0.2, 16, p.segments ?? 32);
    case 'curve': {
      const pts = (p.points && p.points.length >= 2
        ? p.points
        : [
            { x: -1, y: 0.4, z: 0 },
            { x: 0, y: 1.0, z: 0.4 },
            { x: 1, y: 0.4, z: 0 },
          ]
      ).map((v) => new THREE.Vector3(v.x, v.y, v.z));
      const spline = new THREE.CatmullRomCurve3(pts);
      return new THREE.TubeGeometry(spline, p.segments ?? 32, p.radius ?? 0.06, 12, false);
    }
    case 'box':
    default: {
      const w = p.width ?? 1;
      const h = p.height ?? 1;
      const d = p.depth ?? 1;
      const hasSubdivide = obj.modifiers.some((m) => m.enabled && m.type === 'subdivide');
      const seg = hasSubdivide ? 6 : 1;
      return new THREE.BoxGeometry(w, h, d, seg, seg, seg);
    }
  }
}

export function buildMeshObject(obj: StudioObject, wireframe: boolean): THREE.Mesh {
  const geom = buildGeometry(obj);
  const mat = new THREE.MeshStandardMaterial({
    color: new THREE.Color(obj.material.color),
    metalness: obj.material.metalness,
    roughness: obj.material.roughness,
    emissive: new THREE.Color(obj.material.emissive),
    wireframe,
  });
  const mesh = new THREE.Mesh(geom, mat);
  mesh.name = obj.name;
  mesh.userData.studioId = obj.id;
  mesh.position.set(obj.position.x, obj.position.y, obj.position.z);
  mesh.rotation.set(obj.rotation.x, obj.rotation.y, obj.rotation.z);
  mesh.scale.set(obj.scale.x, obj.scale.y, obj.scale.z);
  mesh.visible = obj.visible;
  mesh.castShadow = true;
  mesh.receiveShadow = true;
  return mesh;
}
