import { describe, expect, it } from "vitest";
import { render, screen } from "@testing-library/react";
import FormField from "./FormField";

describe("FormField", () => {
  it("links_the_error_to_the_input", () => {
    render(
      <FormField label="Email" name="email" error={["Enter a valid email."]}>
        <input id="email" />
      </FormField>,
    );
    expect(screen.getByRole("alert")).toHaveTextContent("Enter a valid email.");
    expect(screen.getByLabelText("Email")).toHaveAccessibleDescription("Enter a valid email.");
  });

  it("has_no_description_without_an_error", () => {
    render(
      <FormField label="Email" name="email">
        <input id="email" />
      </FormField>,
    );
    expect(screen.getByLabelText("Email")).not.toHaveAttribute("aria-describedby");
  });
});
