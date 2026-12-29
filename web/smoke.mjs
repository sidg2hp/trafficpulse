import assert from "node:assert/strict";
import { chromium } from "playwright-core";
const browser = await chromium.launch({
  executablePath: process.env.BROWSER_PATH,
});
try {
  const page = await browser.newPage({ reducedMotion: "reduce" });
  page.setDefaultTimeout(10000);
  const errors = [];
  page.on("pageerror", (error) => errors.push(error));
  const button = (name) => page.getByRole("button", { name, exact: true });
  const click = (name) => button(name).click();
  await page.goto(process.env.APP_URL || "http://localhost:8010");
  await page.locator("canvas").waitFor();
  await page.keyboard.press("ArrowRight");
  assert.equal(await page.getByRole("slider").inputValue(), "103");
  for (const label of ["Queue heatmap", "Place names"]) {
    const before = await button(label).getAttribute("aria-pressed");
    await click(label);
    assert.notEqual(await button(label).getAttribute("aria-pressed"), before);
    await click(label);
  }
  await page.locator(".delta").getByText(/01:43/).waitFor();
  await click("Fixed time");
  assert.equal(await page.getByRole("slider").inputValue(), "103");
  await click("Forecast");
  await click("Compare");
  await page.getByText("Completed trips").waitFor();
  await click("New simulation");
  await page.getByLabel("Random seed").fill("956");
  await page.getByLabel("Compare fixed time with").selectOption("pressure");
  await click("Run simulation");
  await button("Fresh run").waitFor({ timeout: 90000 });
  await button("Max pressure").waitFor();
  await page.route("**/api/run", (route) => route.abort());
  await click("New simulation");
  await click("Run simulation");
  await page.getByRole("alert").waitFor();
  await page.getByText(/Different inputs/).waitFor();
  await click("Load replay");
  await button("Bus priority").waitFor();
  await click("Review");
  await page.getByRole("button", { name: /EV-02/ }).click();
  await page.getByRole("textbox").fill("Plate illegible");
  assert.equal(await button("Approve").isDisabled(), true);
  await click("Flag");
  await page.getByText("flagged").first().waitFor();
  await page.getByRole("button", { name: /EV-01/ }).click();
  await page
    .getByRole("textbox")
    .fill("Sustained occupancy visible in the clip");
  await click("Approve");
  await page.getByText("Simulated challan").waitFor();
  await page.setViewportSize({ width: 360, height: 780 });
  for (const tab of ["Review", "Compare", "Corridor"]) {
    await click(tab);
    assert.equal(
      await page.evaluate(() => document.body.scrollWidth <= innerWidth),
      true,
      tab,
    );
  }
  assert.deepEqual(errors, []);
  console.log(
    "Passed live run, comparison, playback, failure recovery, incident review and mobile checks.",
  );
} finally {
  await browser.close();
}
