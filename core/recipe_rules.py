from decimal import Decimal, ROUND_CEILING, ROUND_HALF_UP, localcontext


def valid_on(card, day):
    return (not card.effective_from or card.effective_from <= day) and (
        not card.effective_until or day <= card.effective_until)


def applicable(link, day):
    return (link and link.recipe.state == "active" and link.product.is_active
            and link.recipe.company_id == link.product.company_id
            and link.recipe.output_unit == link.product.unit
            and valid_on(link, day) and valid_on(link.recipe, day))


def amount_for(line, output, base):
    with localcontext() as ctx:
        ctx.prec = 50
        value = Decimal(output) * line.quantity * (100 + line.scrap_percent) / (100 * base)
        if line.material.whole_units:
            return value.to_integral_value(rounding=ROUND_CEILING)
        return value.quantize(Decimal("0.001"), rounding=ROUND_HALF_UP)


def check_mass(recipe, lines):
    if recipe.kind == "formula" and recipe.output_unit == "kg":
        if not lines or any(line.material.unit != "kg" for line in lines):
            raise ValueError("Kg karışımında bütün girdileri kg cinsinden tanımlayın.")
        if sum(line.quantity for line in lines) != recipe.output_quantity:
            raise ValueError("Fire hariç bileşen toplamı baz çıktı ağırlığıyla eşleşmeli.")
