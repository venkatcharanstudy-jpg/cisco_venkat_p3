export function validateEmployee(values, includeEid = true) {
  const errors = {};
  const name = values.name.trim();
  const designation = values.designation.trim();
  const age = Number(values.age);
  const salaryText = String(values.salary).trim();
  const salary = Number(salaryText);

  if (includeEid) {
    const eid = Number(values.eid);
    if (!Number.isInteger(eid) || eid < 1) {
      errors.eid = "Enter a positive whole-number employee ID.";
    }
  }
  if (name.length < 2 || name.length > 100) {
    errors.name = "Name must be 2 to 100 characters.";
  }
  if (!Number.isInteger(age) || age < 18 || age > 100) {
    errors.age = "Age must be a whole number from 18 to 100.";
  }
  if (!/^(?:\d+)(?:\.\d{1,2})?$/.test(salaryText) || !Number.isFinite(salary) || salary < 0 || salary > 9999999999.99) {
    errors.salary = "Enter a non-negative salary with up to 2 decimal places.";
  }
  if (designation.length < 2 || designation.length > 100) {
    errors.designation = "Designation must be 2 to 100 characters.";
  }

  return errors;
}