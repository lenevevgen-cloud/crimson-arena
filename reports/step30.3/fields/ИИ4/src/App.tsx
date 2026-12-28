export default function App() {
  return (
    <div className="min-h-screen bg-neutral-950 flex flex-col items-center justify-center p-4">
      <div className="relative w-full max-w-[min(90vh,1024px)] aspect-square">
        <img
          src="/images/arena-swamp.png"
          alt="Игровая арена: болото"
          className="w-full h-full object-contain select-none"
          draggable={false}
        />
      </div>
    </div>
  );
}
