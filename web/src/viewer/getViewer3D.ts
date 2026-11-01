import * as THREE from "three";
import type { GroundMotionResult } from "../data-model.ts";

export function createGroundMotionViewer3D(container: HTMLElement): {
  update: (res: GroundMotionResult) => void;
} {
  const scene = new THREE.Scene();
  scene.background = new THREE.Color(0x070b12);

  const camera = new THREE.PerspectiveCamera(45, 1, 0.1, 200);
  camera.position.set(16, 12, 22);
  camera.lookAt(0, 3, 0);

  const renderer = new THREE.WebGLRenderer({ antialias: true });
  container.appendChild(renderer.domElement);

  const ambient = new THREE.AmbientLight(0xffffff, 0.75);
  const dir = new THREE.DirectionalLight(0xffffff, 0.9);
  dir.position.set(12, 20, 15);
  scene.add(ambient, dir);

  const group = new THREE.Group();
  scene.add(group);

  const resize = () => {
    const w = container.clientWidth || 640;
    const h = container.clientHeight || 480;
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
    renderer.setSize(w, h);
  };
  window.addEventListener("resize", resize);
  setTimeout(resize, 0);

  let phase = 0;
  const animate = () => {
    requestAnimationFrame(animate);
    phase += 0.05;
    group.children.forEach((c) => {
      if (c.userData.isOscillator) {
        const omega = c.userData.omega || 4;
        const amp = c.userData.dispAmp || 0.2;
        c.position.x = c.userData.baseX + Math.sin(phase * omega) * amp;
      }
    });
    renderer.render(scene, camera);
  };
  animate();

  return {
    update(res: GroundMotionResult) {
      while (group.children.length > 0) group.remove(group.children[0]);

      // Array 3D de osciladores SDOF con masa puntual en cabeza
      const n = res.nodes.length;
      const spanX = 22;
      const stepX = spanX / Math.max(n - 1, 1);

      res.nodes.forEach((node, idx) => {
        const xPos = -spanX / 2 + idx * stepX;
        const h = Math.min(7.5, Math.max(1.8, node.periodS * 2.2));
        const saRatio = Math.min(1, node.saG / Math.max(res.maxSaG, 0.1));

        const stemGeo = new THREE.CylinderGeometry(0.06, 0.06, h, 8);
        const stemMat = new THREE.MeshStandardMaterial({ color: 0x64748b });
        const stem = new THREE.Mesh(stemGeo, stemMat);
        stem.position.set(xPos, h / 2, 0);
        group.add(stem);

        const color = new THREE.Color().setHSL(0.95 - 0.65 * saRatio, 0.9, 0.55);
        const massGeo = new THREE.SphereGeometry(0.32, 16, 16);
        const massMat = new THREE.MeshStandardMaterial({ color });
        const mass = new THREE.Mesh(massGeo, massMat);
        mass.position.set(xPos, h, 0);
        mass.userData = {
          isOscillator: true,
          baseX: xPos,
          omega: node.omegaRadS * 0.15,
          dispAmp: Math.min(1.2, node.sdM * 8.0 + 0.1),
        };
        group.add(mass);
      });
    },
  };
}
