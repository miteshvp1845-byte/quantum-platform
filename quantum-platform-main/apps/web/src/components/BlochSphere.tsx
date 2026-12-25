"use client";
import { useEffect, useRef } from "react";
import * as THREE from "three";
import { BlochVector } from "@/lib/quantumApi";
export default function BlochSphere({ vector }: { vector: BlochVector }) {
  const mountRef = useRef<HTMLDivElement | null>(null);
  useEffect(() => {
    const container = mountRef.current;
    if (!container) return;
    const width = 160;
    const height = 160;
    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(40, width / height, 0.1, 100);
    camera.position.set(2.2, 1.6, 2.4);
    camera.lookAt(0, 0, 0);
    const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
    renderer.setSize(width, height);
    container.innerHTML = "";
    container.appendChild(renderer.domElement);
    const sphere = new THREE.Mesh(
      new THREE.SphereGeometry(1, 20, 14),
      new THREE.MeshBasicMaterial({ color: 0x334155, wireframe: true, transparent: true, opacity: 0.45 })
    );
    scene.add(sphere);
    const addAxis = (to: THREE.Vector3, color: number) => {
      const geom = new THREE.BufferGeometry().setFromPoints([to.clone().negate(), to]);
      scene.add(new THREE.Line(geom, new THREE.LineBasicMaterial({ color })));
    };
    // Quantum (x, y, z) -> Three.js (x, z, -y)
    addAxis(new THREE.Vector3(1.2, 0, 0), 0xef4444);
    addAxis(new THREE.Vector3(0, 1.2, 0), 0x22c55e);
    addAxis(new THREE.Vector3(0, 0, -1.2), 0x3b82f6);
    const dir = new THREE.Vector3(vector.x, vector.z, -vector.y);
    const len = dir.length();
    if (len > 1e-4) {
      const arrow = new THREE.ArrowHelper(dir.clone().normalize(), new THREE.Vector3(0, 0, 0), len, 0xfacc15, 0.2, 0.12);
      scene.add(arrow);
    }
    let animId = 0;
    const animate = () => {
      animId = requestAnimationFrame(animate);
      sphere.rotation.y += 0.004;
      renderer.render(scene, camera);
    };
    animate();
    return () => {
      cancelAnimationFrame(animId);
      renderer.dispose();
    };
  }, [vector.x, vector.y, vector.z]);
  return (
    <div className="flex flex-col items-center rounded-lg border border-slate-800 bg-slate-950/70 p-2.5">
      <span className="text-xs font-mono text-slate-300">q[{vector.qubit}]</span>
      <div ref={mountRef} className="w-[160px] h-[160px]" />
      <span className="text-[11px] font-mono text-slate-400">
        ({vector.x.toFixed(2)}, {vector.y.toFixed(2)}, {vector.z.toFixed(2)})
      </span>
    </div>
  );
}
