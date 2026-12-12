def transition(order, lot, action, qty, consumed=0, scrap=0):
    """Compute changes on locked records. Material consumption includes material scrap."""
    factory = order.company.manufacturing
    if qty < 1:
        raise ValueError("Miktar en az 1 olmalı.")
    if action == "start" and not order.started:
        needed = order.needed
        if needed > lot.available:
            raise ValueError("Serbest stok yetersiz.")
        lot.available -= needed
        order.reserved = needed
        order.started = True
        return "İş emri açıldı" if factory else "Stok ayrıldı"
    if not order.started:
        raise ValueError("Önce stok ayırın.")
    if action == "produce" and factory and qty <= order.to_make:
        expected = qty * order.product.units_per_item
        if consumed < expected or scrap < 0 or scrap > consumed - expected:
            raise ValueError("Tüketim reçeteyi ve bildirilen fireyi karşılamalı.")
        extra = max(0, consumed - order.reserved)
        if extra > lot.available:
            raise ValueError("Bu lotta yeterli malzeme yok.")
        lot.available -= extra
        order.reserved = max(0, order.reserved - consumed)
        order.produced += qty
        if order.to_make == 0:
            lot.available += order.reserved
            order.reserved = 0
        return f"Üretim · {lot.code} · tüketim {consumed} · fire {scrap}"
    if action == "approve" and factory and qty <= order.pending:
        order.approved += qty
        return "Kalite onayı"
    if action == "ship" and qty <= order.ready and qty <= order.remaining:
        order.shipped += qty
        if not factory:
            order.reserved -= qty
        return "Sevk"
    raise ValueError("İşlem için uygun miktarı ve önceki adımı kontrol edin.")
