import { EvaluationTrial } from "@/app/components/advisor/evaluation-trial";
import { SoiTinScreen } from "@/app/components/soi-tin/soi-tin-screen";

export default async function JobScanPage({
  searchParams,
}: { searchParams?: Promise<{ mode?: string | string[] }> } = {}) {
  const params = await searchParams;
  const screen = (
    <section className="flex flex-col gap-4 py-8">
      <h1 className="m-0 text-title text-text">Soi tin</h1>
      <p className="m-0 max-w-[65ch] text-body-md leading-relaxed text-text-secondary">
        Dán một tin tuyển dụng để đối chiếu kỹ năng của tin với thị trường và với kỹ năng bạn đã có.
      </p>
      <SoiTinScreen />
    </section>
  );
  return params?.mode === "eval" ? <EvaluationTrial initialRole="">{screen}</EvaluationTrial> : screen;
}
