// Firma en formulario web - sin @odoo-module para que se cargue como script normal

(function () {
    "use strict";

    function initSignatureForm(form) {
        var required = form.dataset.signatureRequired === "1";
        var wrap = form.querySelector(".js_signature_wrap");
        var canvas = form.querySelector(".js_signature_canvas");
        var clearBtn = form.querySelector(".js_signature_clear");
        var hidden = form.querySelector(".js_signature_b64");
        var error = form.querySelector(".js_signature_error");

        if (!wrap || !canvas || !hidden) {
            return;
        }

        var ctx = canvas.getContext("2d");
        var drawing = false;
        var moved = false;
        var lastX = 0;
        var lastY = 0;

        function resizeCanvas() {
            var rect = canvas.getBoundingClientRect();
            // Si el canvas aún no tiene dimensiones reales, reintentar
            if (rect.width === 0 || rect.height === 0) {
                setTimeout(resizeCanvas, 50);
                return;
            }
            var ratio = window.devicePixelRatio || 1;
            canvas.width = Math.floor(rect.width * ratio);
            canvas.height = Math.floor(rect.height * ratio);
            ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
            ctx.lineWidth = 2;
            ctx.lineCap = "round";
            ctx.lineJoin = "round";
            ctx.strokeStyle = "#111111";
            ctx.fillStyle = "#ffffff";
            ctx.fillRect(0, 0, rect.width, rect.height);
            moved = false;
            hidden.value = "";
            if (error) {
                error.style.display = "none";
            }
        }

        function getPos(ev) {
            var rect = canvas.getBoundingClientRect();
            var touch = ev.touches && ev.touches[0];
            var clientX = touch ? touch.clientX : ev.clientX;
            var clientY = touch ? touch.clientY : ev.clientY;
            return {
                x: clientX - rect.left,
                y: clientY - rect.top,
            };
        }

        function start(ev) {
            drawing = true;
            var p = getPos(ev);
            lastX = p.x;
            lastY = p.y;
            // Pinta un punto para clicks sin movimiento
            ctx.beginPath();
            ctx.arc(p.x, p.y, ctx.lineWidth / 2, 0, Math.PI * 2);
            ctx.fillStyle = "#111111";
            ctx.fill();
            if (error) {
                error.style.display = "none";
            }
            ev.preventDefault();
        }

        function move(ev) {
            if (!drawing) {
                return;
            }
            var p = getPos(ev);
            ctx.beginPath();
            ctx.moveTo(lastX, lastY);
            ctx.lineTo(p.x, p.y);
            ctx.stroke();
            lastX = p.x;
            lastY = p.y;
            moved = true;
            ev.preventDefault();
        }

        function end(ev) {
            if (!drawing) {
                return;
            }
            drawing = false;
            // Guardar siempre aunque sea un punto
            try {
                var dataUrl = canvas.toDataURL("image/png");
                hidden.value = dataUrl.split(",")[1] || "";
                moved = true;
            } catch (e) {
                // canvas contaminado (cross-origin), ignorar
            }
            ev.preventDefault();
        }

        function clear() {
            drawing = false;
            moved = false;
            hidden.value = "";
            resizeCanvas();
        }

        // Inicializar canvas con retraso para garantizar layout correcto
        setTimeout(resizeCanvas, 0);
        window.addEventListener("resize", resizeCanvas);

        // Eventos ratón
        canvas.addEventListener("mousedown", start);
        canvas.addEventListener("mousemove", move);
        window.addEventListener("mouseup", end);

        // Eventos táctiles (passive:false para poder llamar preventDefault)
        canvas.addEventListener("touchstart", start, { passive: false });
        canvas.addEventListener("touchmove", move, { passive: false });
        window.addEventListener("touchend", end, { passive: false });

        if (clearBtn) {
            clearBtn.addEventListener("click", function (ev) {
                ev.preventDefault();
                clear();
            });
        }

        form.addEventListener("submit", function (ev) {
            if (!required) {
                return;
            }
            if (!moved || !hidden.value) {
                if (error) {
                    error.style.display = "block";
                }
                wrap.scrollIntoView({ behavior: "smooth", block: "center" });
                ev.preventDefault();
            }
        });
    }

    function initAll() {
        var forms = document.querySelectorAll("form.js_curso_inscripcion_form");
        for (var i = 0; i < forms.length; i++) {
            initSignatureForm(forms[i]);
        }
    }

    // Inicializar tanto en DOMContentLoaded como en load por si acaso
    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", initAll);
    } else {
        // DOM ya listo (Odoo puede haber cargado el script tarde)
        initAll();
    }
})();
