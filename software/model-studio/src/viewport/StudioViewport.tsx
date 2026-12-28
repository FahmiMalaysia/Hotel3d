import React, { useEffect, useRef } from 'react';
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { TransformControls } from 'three/addons/controls/TransformControls.js';
import type { StudioObject, TransformTool, Vec3, ViewportShading } from '../scene/types';
import { buildMeshObject } from '../geometry/builders';

interface Props {
  objects: StudioObject[];
  selectedId: string | null;
  shading: ViewportShading;
  tool: TransformTool;
  showGrid: boolean;
  showAxes: boolean;
  onSelect: (id: string | null) => void;
  onTransformCommit: (id: string, pos: Vec3, rot: Vec3, scale: Vec3) => void;
}

export const StudioViewport: React.FC<Props> = ({
  objects,
  selectedId,
  shading,
  tool,
  showGrid,
  showAxes,
  onSelect,
  onTransformCommit,
}) => {
  const mountRef = useRef<HTMLDivElement | null>(null);
  const sceneRef = useRef<THREE.Scene | null>(null);
  const cameraRef = useRef<THREE.PerspectiveCamera | null>(null);
  const rendererRef = useRef<THREE.WebGLRenderer | null>(null);
  const orbitRef = useRef<OrbitControls | null>(null);
  const gizmoRef = useRef<TransformControls | null>(null);
  const meshesRef = useRef<Map<string, THREE.Mesh>>(new Map());
  const gridRef = useRef<THREE.GridHelper | null>(null);
  const axesRef = useRef<THREE.AxesHelper | null>(null);
  const onSelectRef = useRef(onSelect);
  const onCommitRef = useRef(onTransformCommit);
  onSelectRef.current = onSelect;
  onCommitRef.current = onTransformCommit;

  useEffect(() => {
    const el = mountRef.current;
    if (!el) return;

    const scene = new THREE.Scene();
    scene.background = new THREE.Color('#1f2228');
    sceneRef.current = scene;

    const camera = new THREE.PerspectiveCamera(48, el.clientWidth / Math.max(1, el.clientHeight), 0.05, 200);
    camera.position.set(4.5, 3.2, 5.2);
    cameraRef.current = camera;

    const renderer = new THREE.WebGLRenderer({ antialias: true });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    renderer.setSize(el.clientWidth, el.clientHeight);
    renderer.shadowMap.enabled = true;
    rendererRef.current = renderer;
    el.appendChild(renderer.domElement);

    const hemi = new THREE.HemisphereLight(0xf1f5f9, 0x334155, 1.0);
    scene.add(hemi);
    const dir = new THREE.DirectionalLight(0xffffff, 1.35);
    dir.position.set(6, 10, 7);
    dir.castShadow = true;
    scene.add(dir);

    const grid = new THREE.GridHelper(16, 16, 0x4b5563, 0x2f333a);
    scene.add(grid);
    gridRef.current = grid;

    const axes = new THREE.AxesHelper(2.5);
    scene.add(axes);
    axesRef.current = axes;

    const orbit = new OrbitControls(camera, renderer.domElement);
    orbit.enableDamping = true;
    orbit.dampingFactor = 0.08;
    orbitRef.current = orbit;

    const gizmo = new TransformControls(camera, renderer.domElement);
    gizmo.setSize(0.8);
    gizmo.addEventListener('dragging-changed', (e) => {
      orbit.enabled = !e.value;
    });
    gizmo.addEventListener('mouseUp', () => {
      const obj = gizmo.object;
      if (obj && obj.userData.studioId) {
        onCommitRef.current(
          obj.userData.studioId,
          { x: Number(obj.position.x.toFixed(3)), y: Number(obj.position.y.toFixed(3)), z: Number(obj.position.z.toFixed(3)) },
          { x: Number(obj.rotation.x.toFixed(3)), y: Number(obj.rotation.y.toFixed(3)), z: Number(obj.rotation.z.toFixed(3)) },
          { x: Number(obj.scale.x.toFixed(3)), y: Number(obj.scale.y.toFixed(3)), z: Number(obj.scale.z.toFixed(3)) }
        );
      }
    });
    scene.add(gizmo.getHelper());
    gizmoRef.current = gizmo;

    const raycaster = new THREE.Raycaster();
    const pointer = new THREE.Vector2();
    let downX = 0;
    let downY = 0;
    const onPointerDown = (e: PointerEvent) => {
      downX = e.clientX;
      downY = e.clientY;
    };
    const onPointerUp = (e: PointerEvent) => {
      if (Math.hypot(e.clientX - downX, e.clientY - downY) > 5) return;
      const rect = renderer.domElement.getBoundingClientRect();
      pointer.x = ((e.clientX - rect.left) / rect.width) * 2 - 1;
      pointer.y = -((e.clientY - rect.top) / rect.height) * 2 + 1;
      raycaster.setFromCamera(pointer, camera);
      const targets = Array.from(meshesRef.current.values()).filter((m) => m.visible);
      const hits = raycaster.intersectObjects(targets, false);
      if (hits.length > 0 && hits[0].object.userData.studioId) {
        onSelectRef.current(hits[0].object.userData.studioId);
      }
    };
    renderer.domElement.addEventListener('pointerdown', onPointerDown);
    renderer.domElement.addEventListener('pointerup', onPointerUp);

    const onResize = () => {
      const w = el.clientWidth;
      const h = Math.max(1, el.clientHeight);
      camera.aspect = w / h;
      camera.updateProjectionMatrix();
      renderer.setSize(w, h);
    };
    const ro = new ResizeObserver(onResize);
    ro.observe(el);

    let raf = 0;
    const loop = () => {
      raf = requestAnimationFrame(loop);
      orbit.update();
      renderer.render(scene, camera);
    };
    loop();

    return () => {
      cancelAnimationFrame(raf);
      ro.disconnect();
      renderer.domElement.removeEventListener('pointerdown', onPointerDown);
      renderer.domElement.removeEventListener('pointerup', onPointerUp);
      orbit.dispose();
      gizmo.dispose();
      renderer.dispose();
      el.removeChild(renderer.domElement);
    };
  }, []);

  useEffect(() => {
    if (gridRef.current) gridRef.current.visible = showGrid;
    if (axesRef.current) axesRef.current.visible = showAxes;
  }, [showGrid, showAxes]);

  useEffect(() => {
    if (gizmoRef.current) {
      gizmoRef.current.setMode(tool);
    }
  }, [tool]);

  useEffect(() => {
    const scene = sceneRef.current;
    const gizmo = gizmoRef.current;
    if (!scene || !gizmo) return;

    gizmo.detach();
    for (const m of meshesRef.current.values()) {
      scene.remove(m);
      m.geometry.dispose();
      (m.material as THREE.Material).dispose();
    }
    meshesRef.current.clear();

    const wireframe = shading === 'wireframe';
    for (const obj of objects) {
      const mesh = buildMeshObject(obj, wireframe);
      scene.add(mesh);
      meshesRef.current.set(obj.id, mesh);
    }

    if (selectedId) {
      const sel = meshesRef.current.get(selectedId);
      const meta = objects.find((o) => o.id === selectedId);
      if (sel && sel.visible && meta && !meta.locked) {
        gizmo.attach(sel);
      }
    }
  }, [objects, selectedId, shading]);

  return (
    <div
      ref={mountRef}
      style={{ width: '100%', height: '100%', position: 'relative', touchAction: 'none' }}
    />
  );
};
