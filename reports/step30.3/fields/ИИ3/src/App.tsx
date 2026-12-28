export default function App() {
  return (
    <div className="flex min-h-screen items-center justify-center bg-neutral-950 p-4">
      <figure className="flex w-full max-w-[1024px] flex-col items-center gap-3">
        <img
          src="/images/arena-graveyard.png"
          alt="Игровая арена: заброшенное кладбище, вид сверху"
          width={1024}
          height={1024}
          className="aspect-square w-full rounded-lg object-contain shadow-2xl shadow-black/60"
        />
        <figcaption className="text-sm tracking-wide text-neutral-500">
          Арена: заброшенное кладбище — вид сверху
        </figcaption>
      </figure>
    </div>
  );
}
