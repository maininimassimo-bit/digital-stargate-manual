var map_63d61e455c3e84b36b25085182d8594b = L.map(
                "map_63d61e455c3e84b36b25085182d8594b",
                {
                    center: [42.48016726767645, 11.563335303045305],
                    crs: L.CRS.EPSG3857,
                    ...{
  "zoom": 11,
  "zoomControl": true,
  "preferCanvas": false,
}

                }
            );





            var tile_layer_e6db5380f58b5e31da95e93a83c1fc14 = L.tileLayer(
                "https://tile.openstreetmap.org/{z}/{x}/{y}.png",
                {
  "minZoom": 0,
  "maxZoom": 19,
  "maxNativeZoom": 19,
  "noWrap": false,
  "attribution": "\u0026copy; \u003ca href=\"https://www.openstreetmap.org/copyright\"\u003eOpenStreetMap\u003c/a\u003e contributors",
  "subdomains": "abc",
  "detectRetina": false,
  "tms": false,
  "opacity": 1,
}

            );


            tile_layer_e6db5380f58b5e31da95e93a83c1fc14.addTo(map_63d61e455c3e84b36b25085182d8594b);


            var marker_492368a73ceec412fab54decbdba7779 = L.marker(
                [42.48016726767645, 11.563335303045305],
                {
}
            ).addTo(map_63d61e455c3e84b36b25085182d8594b);


            var icon_e8f5c8cc6c1ee472b043ca9673ccd7f6 = L.AwesomeMarkers.icon(
                {
  "markerColor": "green",
  "iconColor": "white",
  "icon": "home",
  "prefix": "glyphicon",
  "extraClasses": "fa-rotate-0",
}
            );


        var popup_626423e650144b2006c2b8266878f2c0 = L.popup({
  "maxWidth": "100%",
});



                var html_129d078746f1015179d962c64ec95e1a = $(`<div id="html_129d078746f1015179d962c64ec95e1a" style="width: 100.0%; height: 100.0%;">Quota terreno DEM circa 152-153 m</div>`)[0];
                popup_626423e650144b2006c2b8266878f2c0.setContent(html_129d078746f1015179d962c64ec95e1a);



        marker_492368a73ceec412fab54decbdba7779.bindPopup(popup_626423e650144b2006c2b8266878f2c0)
        ;




            marker_492368a73ceec412fab54decbdba7779.bindTooltip(
                `<div>
                     Cupola - WGS84
                 </div>`,
                {
  "sticky": true,
}
            );


                {
                    const element = marker_492368a73ceec412fab54decbdba7779.getElement();
                    if (element) {
                        element.style.width = "";
                        element.style.height = "";
                        element.style.marginLeft = "";
                        element.style.marginTop = "";
                    }
                }
                marker_492368a73ceec412fab54decbdba7779.setIcon(icon_e8f5c8cc6c1ee472b043ca9673ccd7f6);


            var marker_923f25ff1fd893d6d678ced8ec5fe0df = L.marker(
                [42.34449, 11.60975],
                {
}
            ).addTo(map_63d61e455c3e84b36b25085182d8594b);


            var icon_6e8f06bf05b46440ecceda046778744b = L.AwesomeMarkers.icon(
                {
  "markerColor": "blue",
  "iconColor": "white",
  "icon": "info-sign",
  "prefix": "glyphicon",
  "extraClasses": "fa-rotate-0",
}
            );


        var popup_5a69e795d4c5c45615c6cb8a962e6195 = L.popup({
  "maxWidth": "100%",
});



                var html_1f767e68edcb8ae718f275197785002c = $(`<div id="html_1f767e68edcb8ae718f275197785002c" style="width: 100.0%; height: 100.0%;">Str. della Macchia | 15.55 km | vero 165.8° | magnetico 161.8° | ubicazione provvisoria</div>`)[0];
                popup_5a69e795d4c5c45615c6cb8a962e6195.setContent(html_1f767e68edcb8ae718f275197785002c);



        marker_923f25ff1fd893d6d678ced8ec5fe0df.bindPopup(popup_5a69e795d4c5c45615c6cb8a962e6195)
        ;




            marker_923f25ff1fd893d6d678ced8ec5fe0df.bindTooltip(
                `<div>
                     Str. della Macchia | 15.55 km | vero 165.8° | magnetico 161.8° | ubicazione provvisoria
                 </div>`,
                {
  "sticky": true,
}
            );


                {
                    const element = marker_923f25ff1fd893d6d678ced8ec5fe0df.getElement();
                    if (element) {
                        element.style.width = "";
                        element.style.height = "";
                        element.style.marginLeft = "";
                        element.style.marginTop = "";
                    }
                }
                marker_923f25ff1fd893d6d678ced8ec5fe0df.setIcon(icon_6e8f06bf05b46440ecceda046778744b);


            var poly_line_f64be72f7e8bfedcb97e7d2df147f99f = L.polyline(
                [[42.48016726767645, 11.563335303045305], [42.34449, 11.60975]],
                {"bubblingMouseEvents": true, "color": "blue", "dashArray": null, "dashOffset": null, "fill": false, "fillColor": "blue", "fillOpacity": 0.2, "fillRule": "evenodd", "lineCap": "round", "lineJoin": "round", "noClip": false, "opacity": 0.6, "smoothFactor": 1.0, "stroke": true, "weight": 2}
            ).addTo(map_63d61e455c3e84b36b25085182d8594b);


            poly_line_f64be72f7e8bfedcb97e7d2df147f99f.bindTooltip(
                `<div>
                     Str. della Macchia | 15.55 km | vero 165.8° | magnetico 161.8° | ubicazione provvisoria
                 </div>`,
                {
  "sticky": true,
}
            );


            var marker_d5ccd46d4cfcca243b6d60c709bab0fa = L.marker(
                [42.34252, 11.61552],
                {
}
            ).addTo(map_63d61e455c3e84b36b25085182d8594b);


            var icon_14b4448816441870d4f85ff0a15ff8a7 = L.AwesomeMarkers.icon(
                {
  "markerColor": "blue",
  "iconColor": "white",
  "icon": "info-sign",
  "prefix": "glyphicon",
  "extraClasses": "fa-rotate-0",
}
            );


        var popup_d0db714813e8bb17a9bb31ac7b06d8f2 = L.popup({
  "maxWidth": "100%",
});



                var html_46432c05c918a298659544554c919a39 = $(`<div id="html_46432c05c918a298659544554c919a39" style="width: 100.0%; height: 100.0%;">Via Aurelia | 15.88 km | vero 164.3° | magnetico 160.3° | ubicazione provvisoria</div>`)[0];
                popup_d0db714813e8bb17a9bb31ac7b06d8f2.setContent(html_46432c05c918a298659544554c919a39);



        marker_d5ccd46d4cfcca243b6d60c709bab0fa.bindPopup(popup_d0db714813e8bb17a9bb31ac7b06d8f2)
        ;




            marker_d5ccd46d4cfcca243b6d60c709bab0fa.bindTooltip(
                `<div>
                     Via Aurelia | 15.88 km | vero 164.3° | magnetico 160.3° | ubicazione provvisoria
                 </div>`,
                {
  "sticky": true,
}
            );


                {
                    const element = marker_d5ccd46d4cfcca243b6d60c709bab0fa.getElement();
                    if (element) {
                        element.style.width = "";
                        element.style.height = "";
                        element.style.marginLeft = "";
                        element.style.marginTop = "";
                    }
                }
                marker_d5ccd46d4cfcca243b6d60c709bab0fa.setIcon(icon_14b4448816441870d4f85ff0a15ff8a7);


            var poly_line_d9fc67b038dfff437b25a316e443da0f = L.polyline(
                [[42.48016726767645, 11.563335303045305], [42.34252, 11.61552]],
                {"bubblingMouseEvents": true, "color": "blue", "dashArray": null, "dashOffset": null, "fill": false, "fillColor": "blue", "fillOpacity": 0.2, "fillRule": "evenodd", "lineCap": "round", "lineJoin": "round", "noClip": false, "opacity": 0.6, "smoothFactor": 1.0, "stroke": true, "weight": 2}
            ).addTo(map_63d61e455c3e84b36b25085182d8594b);


            poly_line_d9fc67b038dfff437b25a316e443da0f.bindTooltip(
                `<div>
                     Via Aurelia | 15.88 km | vero 164.3° | magnetico 160.3° | ubicazione provvisoria
                 </div>`,
                {
  "sticky": true,
}
            );


            var marker_fc627b9cf9fa3ddb601e3142d07b0d81 = L.marker(
                [42.34539, 11.61909],
                {
}
            ).addTo(map_63d61e455c3e84b36b25085182d8594b);


            var icon_02267c4f0e2ec3c3d78aab0c690e73ae = L.AwesomeMarkers.icon(
                {
  "markerColor": "red",
  "iconColor": "white",
  "icon": "info-sign",
  "prefix": "glyphicon",
  "extraClasses": "fa-rotate-0",
}
            );


        var popup_3b6dc17b4b1b540c30e631d1ad378300 = L.popup({
  "maxWidth": "100%",
});



                var html_0e4de1ac54892d7d728d9b915ba997cf = $(`<div id="html_0e4de1ac54892d7d728d9b915ba997cf" style="width: 100.0%; height: 100.0%;">Torre Acquedotto | 15.66 km | vero 162.9° | magnetico 159.0° | ubicazione provvisoria</div>`)[0];
                popup_3b6dc17b4b1b540c30e631d1ad378300.setContent(html_0e4de1ac54892d7d728d9b915ba997cf);



        marker_fc627b9cf9fa3ddb601e3142d07b0d81.bindPopup(popup_3b6dc17b4b1b540c30e631d1ad378300)
        ;




            marker_fc627b9cf9fa3ddb601e3142d07b0d81.bindTooltip(
                `<div>
                     Torre Acquedotto | 15.66 km | vero 162.9° | magnetico 159.0° | ubicazione provvisoria
                 </div>`,
                {
  "sticky": true,
}
            );


                {
                    const element = marker_fc627b9cf9fa3ddb601e3142d07b0d81.getElement();
                    if (element) {
                        element.style.width = "";
                        element.style.height = "";
                        element.style.marginLeft = "";
                        element.style.marginTop = "";
                    }
                }
                marker_fc627b9cf9fa3ddb601e3142d07b0d81.setIcon(icon_02267c4f0e2ec3c3d78aab0c690e73ae);


            var poly_line_887d559eb7a1b01b8f54dd771d1344df = L.polyline(
                [[42.48016726767645, 11.563335303045305], [42.34539, 11.61909]],
                {"bubblingMouseEvents": true, "color": "red", "dashArray": null, "dashOffset": null, "fill": false, "fillColor": "red", "fillOpacity": 0.2, "fillRule": "evenodd", "lineCap": "round", "lineJoin": "round", "noClip": false, "opacity": 0.6, "smoothFactor": 1.0, "stroke": true, "weight": 2}
            ).addTo(map_63d61e455c3e84b36b25085182d8594b);


            poly_line_887d559eb7a1b01b8f54dd771d1344df.bindTooltip(
                `<div>
                     Torre Acquedotto | 15.66 km | vero 162.9° | magnetico 159.0° | ubicazione provvisoria
                 </div>`,
                {
  "sticky": true,
}
            );


            var marker_68ea974fe19d32783b60a4c19b7a0058 = L.marker(
                [42.29538, 11.63406],
                {
}
            ).addTo(map_63d61e455c3e84b36b25085182d8594b);


            var icon_de544dc74084e2a45b380f3e2de69cfc = L.AwesomeMarkers.icon(
                {
  "markerColor": "blue",
  "iconColor": "white",
  "icon": "info-sign",
  "prefix": "glyphicon",
  "extraClasses": "fa-rotate-0",
}
            );


        var popup_0138e4e5f6a3ddc99d250ecb2f369d5c = L.popup({
  "maxWidth": "100%",
});



                var html_9ecfc9a65ec93f607a528db8b425d195 = $(`<div id="html_9ecfc9a65ec93f607a528db8b425d195" style="width: 100.0%; height: 100.0%;">Campeggio Riva dei Tarquini | 21.34 km | vero 164.1° | magnetico 160.2° | ubicazione provvisoria</div>`)[0];
                popup_0138e4e5f6a3ddc99d250ecb2f369d5c.setContent(html_9ecfc9a65ec93f607a528db8b425d195);



        marker_68ea974fe19d32783b60a4c19b7a0058.bindPopup(popup_0138e4e5f6a3ddc99d250ecb2f369d5c)
        ;




            marker_68ea974fe19d32783b60a4c19b7a0058.bindTooltip(
                `<div>
                     Campeggio Riva dei Tarquini | 21.34 km | vero 164.1° | magnetico 160.2° | ubicazione provvisoria
                 </div>`,
                {
  "sticky": true,
}
            );


                {
                    const element = marker_68ea974fe19d32783b60a4c19b7a0058.getElement();
                    if (element) {
                        element.style.width = "";
                        element.style.height = "";
                        element.style.marginLeft = "";
                        element.style.marginTop = "";
                    }
                }
                marker_68ea974fe19d32783b60a4c19b7a0058.setIcon(icon_de544dc74084e2a45b380f3e2de69cfc);


            var poly_line_0a8ef1638cd93f9675ef7e1d5a79794d = L.polyline(
                [[42.48016726767645, 11.563335303045305], [42.29538, 11.63406]],
                {"bubblingMouseEvents": true, "color": "blue", "dashArray": null, "dashOffset": null, "fill": false, "fillColor": "blue", "fillOpacity": 0.2, "fillRule": "evenodd", "lineCap": "round", "lineJoin": "round", "noClip": false, "opacity": 0.6, "smoothFactor": 1.0, "stroke": true, "weight": 2}
            ).addTo(map_63d61e455c3e84b36b25085182d8594b);


            poly_line_0a8ef1638cd93f9675ef7e1d5a79794d.bindTooltip(
                `<div>
                     Campeggio Riva dei Tarquini | 21.34 km | vero 164.1° | magnetico 160.2° | ubicazione provvisoria
                 </div>`,
                {
  "sticky": true,
}
            );


            var marker_f80a9c31d0656a5f24f431c87956860f = L.marker(
                [42.31646, 11.63707],
                {
}
            ).addTo(map_63d61e455c3e84b36b25085182d8594b);


            var icon_e84c505eef329bb16a2e692806eccf8e = L.AwesomeMarkers.icon(
                {
  "markerColor": "blue",
  "iconColor": "white",
  "icon": "info-sign",
  "prefix": "glyphicon",
  "extraClasses": "fa-rotate-0",
}
            );


        var popup_5ebe1bf1cbec6edafbec26a0b18b63f5 = L.popup({
  "maxWidth": "100%",
});



                var html_a8c50669972471575cb04308542c7f1d = $(`<div id="html_a8c50669972471575cb04308542c7f1d" style="width: 100.0%; height: 100.0%;">Str. Murelle Montalto | 19.17 km | vero 161.5° | magnetico 157.5° | ubicazione provvisoria</div>`)[0];
                popup_5ebe1bf1cbec6edafbec26a0b18b63f5.setContent(html_a8c50669972471575cb04308542c7f1d);



        marker_f80a9c31d0656a5f24f431c87956860f.bindPopup(popup_5ebe1bf1cbec6edafbec26a0b18b63f5)
        ;




            marker_f80a9c31d0656a5f24f431c87956860f.bindTooltip(
                `<div>
                     Str. Murelle Montalto | 19.17 km | vero 161.5° | magnetico 157.5° | ubicazione provvisoria
                 </div>`,
                {
  "sticky": true,
}
            );


                {
                    const element = marker_f80a9c31d0656a5f24f431c87956860f.getElement();
                    if (element) {
                        element.style.width = "";
                        element.style.height = "";
                        element.style.marginLeft = "";
                        element.style.marginTop = "";
                    }
                }
                marker_f80a9c31d0656a5f24f431c87956860f.setIcon(icon_e84c505eef329bb16a2e692806eccf8e);


            var poly_line_8f659115f1f7a06bae50db9784a90578 = L.polyline(
                [[42.48016726767645, 11.563335303045305], [42.31646, 11.63707]],
                {"bubblingMouseEvents": true, "color": "blue", "dashArray": null, "dashOffset": null, "fill": false, "fillColor": "blue", "fillOpacity": 0.2, "fillRule": "evenodd", "lineCap": "round", "lineJoin": "round", "noClip": false, "opacity": 0.6, "smoothFactor": 1.0, "stroke": true, "weight": 2}
            ).addTo(map_63d61e455c3e84b36b25085182d8594b);


            poly_line_8f659115f1f7a06bae50db9784a90578.bindTooltip(
                `<div>
                     Str. Murelle Montalto | 19.17 km | vero 161.5° | magnetico 157.5° | ubicazione provvisoria
                 </div>`,
                {
  "sticky": true,
}
            );


            var marker_8787fd0787ae4daa045358af8bc60ff6 = L.marker(
                [42.3449, 11.6229],
                {
}
            ).addTo(map_63d61e455c3e84b36b25085182d8594b);


            var icon_e8d1799beb2b01b5db8d9481c45db85b = L.AwesomeMarkers.icon(
                {
  "markerColor": "orange",
  "iconColor": "white",
  "icon": "info-sign",
  "prefix": "glyphicon",
  "extraClasses": "fa-rotate-0",
}
            );


        var popup_3ad4ed3d9120ca18fe552cd0bf29b800 = L.popup({
  "maxWidth": "100%",
});



                var html_68dbf454501a1b195949f7bfd4cbd79a = $(`<div id="html_68dbf454501a1b195949f7bfd4cbd79a" style="width: 100.0%; height: 100.0%;">eNodeB 320080 (stima OpenCellID cella settore 0) | 15.81 km | vero 161.9° | magnetico 157.9° | ubicazione provvisoria</div>`)[0];
                popup_3ad4ed3d9120ca18fe552cd0bf29b800.setContent(html_68dbf454501a1b195949f7bfd4cbd79a);



        marker_8787fd0787ae4daa045358af8bc60ff6.bindPopup(popup_3ad4ed3d9120ca18fe552cd0bf29b800)
        ;




            marker_8787fd0787ae4daa045358af8bc60ff6.bindTooltip(
                `<div>
                     eNodeB 320080 (stima OpenCellID cella settore 0) | 15.81 km | vero 161.9° | magnetico 157.9° | ubicazione provvisoria
                 </div>`,
                {
  "sticky": true,
}
            );


                {
                    const element = marker_8787fd0787ae4daa045358af8bc60ff6.getElement();
                    if (element) {
                        element.style.width = "";
                        element.style.height = "";
                        element.style.marginLeft = "";
                        element.style.marginTop = "";
                    }
                }
                marker_8787fd0787ae4daa045358af8bc60ff6.setIcon(icon_e8d1799beb2b01b5db8d9481c45db85b);


            var poly_line_573e91c2a4179d358a36d80552842fa2 = L.polyline(
                [[42.48016726767645, 11.563335303045305], [42.3449, 11.6229]],
                {"bubblingMouseEvents": true, "color": "orange", "dashArray": null, "dashOffset": null, "fill": false, "fillColor": "orange", "fillOpacity": 0.2, "fillRule": "evenodd", "lineCap": "round", "lineJoin": "round", "noClip": false, "opacity": 0.6, "smoothFactor": 1.0, "stroke": true, "weight": 2}
            ).addTo(map_63d61e455c3e84b36b25085182d8594b);


            poly_line_573e91c2a4179d358a36d80552842fa2.bindTooltip(
                `<div>
                     eNodeB 320080 (stima OpenCellID cella settore 0) | 15.81 km | vero 161.9° | magnetico 157.9° | ubicazione provvisoria
                 </div>`,
                {
  "sticky": true,
}
            );


            var marker_30fcda0ee94dfbdb0554a0ade1e7340e = L.marker(
                [42.3011, 11.6327],
                {
}
            ).addTo(map_63d61e455c3e84b36b25085182d8594b);


            var icon_2cf2d6a1cc9ee0d7320345c8d0a7bd52 = L.AwesomeMarkers.icon(
                {
  "markerColor": "orange",
  "iconColor": "white",
  "icon": "info-sign",
  "prefix": "glyphicon",
  "extraClasses": "fa-rotate-0",
}
            );


        var popup_56a8123285135d82cb8520d68eca0f9a = L.popup({
  "maxWidth": "100%",
});



                var html_31a91624b8bf6e5e6e7295eafba22332 = $(`<div id="html_31a91624b8bf6e5e6e7295eafba22332" style="width: 100.0%; height: 100.0%;">eNodeB 320310 (stima OpenCellID cella settore 0) | 20.69 km | vero 164.0° | magnetico 160.0° | ubicazione provvisoria</div>`)[0];
                popup_56a8123285135d82cb8520d68eca0f9a.setContent(html_31a91624b8bf6e5e6e7295eafba22332);



        marker_30fcda0ee94dfbdb0554a0ade1e7340e.bindPopup(popup_56a8123285135d82cb8520d68eca0f9a)
        ;




            marker_30fcda0ee94dfbdb0554a0ade1e7340e.bindTooltip(
                `<div>
                     eNodeB 320310 (stima OpenCellID cella settore 0) | 20.69 km | vero 164.0° | magnetico 160.0° | ubicazione provvisoria
                 </div>`,
                {
  "sticky": true,
}
            );


                {
                    const element = marker_30fcda0ee94dfbdb0554a0ade1e7340e.getElement();
                    if (element) {
                        element.style.width = "";
                        element.style.height = "";
                        element.style.marginLeft = "";
                        element.style.marginTop = "";
                    }
                }
                marker_30fcda0ee94dfbdb0554a0ade1e7340e.setIcon(icon_2cf2d6a1cc9ee0d7320345c8d0a7bd52);


            var poly_line_7f89945282a46d38cd93a833eda5d4bf = L.polyline(
                [[42.48016726767645, 11.563335303045305], [42.3011, 11.6327]],
                {"bubblingMouseEvents": true, "color": "orange", "dashArray": null, "dashOffset": null, "fill": false, "fillColor": "orange", "fillOpacity": 0.2, "fillRule": "evenodd", "lineCap": "round", "lineJoin": "round", "noClip": false, "opacity": 0.6, "smoothFactor": 1.0, "stroke": true, "weight": 2}
            ).addTo(map_63d61e455c3e84b36b25085182d8594b);


            poly_line_7f89945282a46d38cd93a833eda5d4bf.bindTooltip(
                `<div>
                     eNodeB 320310 (stima OpenCellID cella settore 0) | 20.69 km | vero 164.0° | magnetico 160.0° | ubicazione provvisoria
                 </div>`,
                {
  "sticky": true,
}
            );


            var marker_b1d105c5e182bd7d22f1bc81d60dff0e = L.marker(
                [42.3595, 11.6447],
                {
}
            ).addTo(map_63d61e455c3e84b36b25085182d8594b);


            var icon_62b2c108c2f8a2f17f5c6398129a35de = L.AwesomeMarkers.icon(
                {
  "markerColor": "orange",
  "iconColor": "white",
  "icon": "info-sign",
  "prefix": "glyphicon",
  "extraClasses": "fa-rotate-0",
}
            );


        var popup_d9c55e9c68a0ed2659446ee37831863a = L.popup({
  "maxWidth": "100%",
});



                var html_2db2811928a3d42196048b3a021dd55e = $(`<div id="html_2db2811928a3d42196048b3a021dd55e" style="width: 100.0%; height: 100.0%;">eNodeB 67444 (stima OpenCellID cella settore 31) | 14.98 km | vero 153.4° | magnetico 149.4° | ubicazione provvisoria</div>`)[0];
                popup_d9c55e9c68a0ed2659446ee37831863a.setContent(html_2db2811928a3d42196048b3a021dd55e);



        marker_b1d105c5e182bd7d22f1bc81d60dff0e.bindPopup(popup_d9c55e9c68a0ed2659446ee37831863a)
        ;




            marker_b1d105c5e182bd7d22f1bc81d60dff0e.bindTooltip(
                `<div>
                     eNodeB 67444 (stima OpenCellID cella settore 31) | 14.98 km | vero 153.4° | magnetico 149.4° | ubicazione provvisoria
                 </div>`,
                {
  "sticky": true,
}
            );


                {
                    const element = marker_b1d105c5e182bd7d22f1bc81d60dff0e.getElement();
                    if (element) {
                        element.style.width = "";
                        element.style.height = "";
                        element.style.marginLeft = "";
                        element.style.marginTop = "";
                    }
                }
                marker_b1d105c5e182bd7d22f1bc81d60dff0e.setIcon(icon_62b2c108c2f8a2f17f5c6398129a35de);


            var poly_line_313338cd1c05993599e81af751aa5552 = L.polyline(
                [[42.48016726767645, 11.563335303045305], [42.3595, 11.6447]],
                {"bubblingMouseEvents": true, "color": "orange", "dashArray": null, "dashOffset": null, "fill": false, "fillColor": "orange", "fillOpacity": 0.2, "fillRule": "evenodd", "lineCap": "round", "lineJoin": "round", "noClip": false, "opacity": 0.6, "smoothFactor": 1.0, "stroke": true, "weight": 2}
            ).addTo(map_63d61e455c3e84b36b25085182d8594b);


            poly_line_313338cd1c05993599e81af751aa5552.bindTooltip(
                `<div>
                     eNodeB 67444 (stima OpenCellID cella settore 31) | 14.98 km | vero 153.4° | magnetico 149.4° | ubicazione provvisoria
                 </div>`,
                {
  "sticky": true,
}
            );


            var marker_39e3348719f8e1765b80d28e06d34ac0 = L.marker(
                [42.50968, 11.4589],
                {
}
            ).addTo(map_63d61e455c3e84b36b25085182d8594b);


            var icon_ae13e9f7b033d622e5c6749e61189228 = L.AwesomeMarkers.icon(
                {
  "markerColor": "blue",
  "iconColor": "white",
  "icon": "info-sign",
  "prefix": "glyphicon",
  "extraClasses": "fa-rotate-0",
}
            );


        var popup_2cfb32d64fe94e289ac32dfcbaac0012 = L.popup({
  "maxWidth": "100%",
});



                var html_b1ffd315cd0170676b9091511a7ce26d = $(`<div id="html_b1ffd315cd0170676b9091511a7ce26d" style="width: 100.0%; height: 100.0%;">Poggio Greppone (Manciano) | 9.19 km | vero 290.9° | magnetico 287.0° | ubicazione provvisoria</div>`)[0];
                popup_2cfb32d64fe94e289ac32dfcbaac0012.setContent(html_b1ffd315cd0170676b9091511a7ce26d);



        marker_39e3348719f8e1765b80d28e06d34ac0.bindPopup(popup_2cfb32d64fe94e289ac32dfcbaac0012)
        ;




            marker_39e3348719f8e1765b80d28e06d34ac0.bindTooltip(
                `<div>
                     Poggio Greppone (Manciano) | 9.19 km | vero 290.9° | magnetico 287.0° | ubicazione provvisoria
                 </div>`,
                {
  "sticky": true,
}
            );


                {
                    const element = marker_39e3348719f8e1765b80d28e06d34ac0.getElement();
                    if (element) {
                        element.style.width = "";
                        element.style.height = "";
                        element.style.marginLeft = "";
                        element.style.marginTop = "";
                    }
                }
                marker_39e3348719f8e1765b80d28e06d34ac0.setIcon(icon_ae13e9f7b033d622e5c6749e61189228);


            var poly_line_5814cd247dd0e62319a88ab10dbd71bf = L.polyline(
                [[42.48016726767645, 11.563335303045305], [42.50968, 11.4589]],
                {"bubblingMouseEvents": true, "color": "blue", "dashArray": null, "dashOffset": null, "fill": false, "fillColor": "blue", "fillOpacity": 0.2, "fillRule": "evenodd", "lineCap": "round", "lineJoin": "round", "noClip": false, "opacity": 0.6, "smoothFactor": 1.0, "stroke": true, "weight": 2}
            ).addTo(map_63d61e455c3e84b36b25085182d8594b);


            poly_line_5814cd247dd0e62319a88ab10dbd71bf.bindTooltip(
                `<div>
                     Poggio Greppone (Manciano) | 9.19 km | vero 290.9° | magnetico 287.0° | ubicazione provvisoria
                 </div>`,
                {
  "sticky": true,
}
            );


            var marker_177a21042d13c654cd7d947e6814d908 = L.marker(
                [42.39611, 11.53823],
                {
}
            ).addTo(map_63d61e455c3e84b36b25085182d8594b);


            var icon_5cc21a8c932ebb4a677bb4d6611c45e0 = L.AwesomeMarkers.icon(
                {
  "markerColor": "blue",
  "iconColor": "white",
  "icon": "info-sign",
  "prefix": "glyphicon",
  "extraClasses": "fa-rotate-0",
}
            );


        var popup_5b0c518254b16f043e4b74118650bb9b = L.popup({
  "maxWidth": "100%",
});



                var html_bba11532d7815906fd4db3666e3d9cef = $(`<div id="html_bba11532d7815906fd4db3666e3d9cef" style="width: 100.0%; height: 100.0%;">Le Memorie (Montalto di Castro) | 9.56 km | vero 192.5° | magnetico 188.5° | ubicazione provvisoria</div>`)[0];
                popup_5b0c518254b16f043e4b74118650bb9b.setContent(html_bba11532d7815906fd4db3666e3d9cef);



        marker_177a21042d13c654cd7d947e6814d908.bindPopup(popup_5b0c518254b16f043e4b74118650bb9b)
        ;




            marker_177a21042d13c654cd7d947e6814d908.bindTooltip(
                `<div>
                     Le Memorie (Montalto di Castro) | 9.56 km | vero 192.5° | magnetico 188.5° | ubicazione provvisoria
                 </div>`,
                {
  "sticky": true,
}
            );


                {
                    const element = marker_177a21042d13c654cd7d947e6814d908.getElement();
                    if (element) {
                        element.style.width = "";
                        element.style.height = "";
                        element.style.marginLeft = "";
                        element.style.marginTop = "";
                    }
                }
                marker_177a21042d13c654cd7d947e6814d908.setIcon(icon_5cc21a8c932ebb4a677bb4d6611c45e0);


            var poly_line_6c62f46261123854c047e92a98237434 = L.polyline(
                [[42.48016726767645, 11.563335303045305], [42.39611, 11.53823]],
                {"bubblingMouseEvents": true, "color": "blue", "dashArray": null, "dashOffset": null, "fill": false, "fillColor": "blue", "fillOpacity": 0.2, "fillRule": "evenodd", "lineCap": "round", "lineJoin": "round", "noClip": false, "opacity": 0.6, "smoothFactor": 1.0, "stroke": true, "weight": 2}
            ).addTo(map_63d61e455c3e84b36b25085182d8594b);


            poly_line_6c62f46261123854c047e92a98237434.bindTooltip(
                `<div>
                     Le Memorie (Montalto di Castro) | 9.56 km | vero 192.5° | magnetico 188.5° | ubicazione provvisoria
                 </div>`,
                {
  "sticky": true,
}
            );


            var marker_6db0cefa542c5529940671b134c43668 = L.marker(
                [42.39559, 11.49558],
                {
}
            ).addTo(map_63d61e455c3e84b36b25085182d8594b);


            var icon_cfe6c56e5aa73a0de6e2ae2e6a08eb45 = L.AwesomeMarkers.icon(
                {
  "markerColor": "blue",
  "iconColor": "white",
  "icon": "info-sign",
  "prefix": "glyphicon",
  "extraClasses": "fa-rotate-0",
}
            );


        var popup_74edb5740cb8c851a09f69358124855c = L.popup({
  "maxWidth": "100%",
});



                var html_f3abd8b83da1771e38e4c31b2ae99a62 = $(`<div id="html_f3abd8b83da1771e38e4c31b2ae99a62" style="width: 100.0%; height: 100.0%;">Via dei Glicini (Pescia Romana) | 10.92 km | vero 210.7° | magnetico 206.7° | ubicazione provvisoria</div>`)[0];
                popup_74edb5740cb8c851a09f69358124855c.setContent(html_f3abd8b83da1771e38e4c31b2ae99a62);



        marker_6db0cefa542c5529940671b134c43668.bindPopup(popup_74edb5740cb8c851a09f69358124855c)
        ;




            marker_6db0cefa542c5529940671b134c43668.bindTooltip(
                `<div>
                     Via dei Glicini (Pescia Romana) | 10.92 km | vero 210.7° | magnetico 206.7° | ubicazione provvisoria
                 </div>`,
                {
  "sticky": true,
}
            );


                {
                    const element = marker_6db0cefa542c5529940671b134c43668.getElement();
                    if (element) {
                        element.style.width = "";
                        element.style.height = "";
                        element.style.marginLeft = "";
                        element.style.marginTop = "";
                    }
                }
                marker_6db0cefa542c5529940671b134c43668.setIcon(icon_cfe6c56e5aa73a0de6e2ae2e6a08eb45);


            var poly_line_b04c6ffe58b81f1c711d0a0d010f0630 = L.polyline(
                [[42.48016726767645, 11.563335303045305], [42.39559, 11.49558]],
                {"bubblingMouseEvents": true, "color": "blue", "dashArray": null, "dashOffset": null, "fill": false, "fillColor": "blue", "fillOpacity": 0.2, "fillRule": "evenodd", "lineCap": "round", "lineJoin": "round", "noClip": false, "opacity": 0.6, "smoothFactor": 1.0, "stroke": true, "weight": 2}
            ).addTo(map_63d61e455c3e84b36b25085182d8594b);


            poly_line_b04c6ffe58b81f1c711d0a0d010f0630.bindTooltip(
                `<div>
                     Via dei Glicini (Pescia Romana) | 10.92 km | vero 210.7° | magnetico 206.7° | ubicazione provvisoria
                 </div>`,
                {
  "sticky": true,
}
            );


            var marker_cc08908d1e20b2f7045a0381b2f4910a = L.marker(
                [42.41274, 11.45833],
                {
}
            ).addTo(map_63d61e455c3e84b36b25085182d8594b);


            var icon_4cb5f966ecebf102b3db67eaabf6a4ac = L.AwesomeMarkers.icon(
                {
  "markerColor": "blue",
  "iconColor": "white",
  "icon": "info-sign",
  "prefix": "glyphicon",
  "extraClasses": "fa-rotate-0",
}
            );


        var popup_b4467c889c8a840ce37768f51475f31d = L.popup({
  "maxWidth": "100%",
});



                var html_65e88865d5fd875ea2a0f26f3dac8572 = $(`<div id="html_65e88865d5fd875ea2a0f26f3dac8572" style="width: 100.0%; height: 100.0%;">Via Aurelia (Capalbio) | 11.43 km | vero 229.1° | magnetico 225.1° | ubicazione provvisoria</div>`)[0];
                popup_b4467c889c8a840ce37768f51475f31d.setContent(html_65e88865d5fd875ea2a0f26f3dac8572);



        marker_cc08908d1e20b2f7045a0381b2f4910a.bindPopup(popup_b4467c889c8a840ce37768f51475f31d)
        ;




            marker_cc08908d1e20b2f7045a0381b2f4910a.bindTooltip(
                `<div>
                     Via Aurelia (Capalbio) | 11.43 km | vero 229.1° | magnetico 225.1° | ubicazione provvisoria
                 </div>`,
                {
  "sticky": true,
}
            );


                {
                    const element = marker_cc08908d1e20b2f7045a0381b2f4910a.getElement();
                    if (element) {
                        element.style.width = "";
                        element.style.height = "";
                        element.style.marginLeft = "";
                        element.style.marginTop = "";
                    }
                }
                marker_cc08908d1e20b2f7045a0381b2f4910a.setIcon(icon_4cb5f966ecebf102b3db67eaabf6a4ac);


            var poly_line_e0e6cd8735272d8eff0bbeab624a3473 = L.polyline(
                [[42.48016726767645, 11.563335303045305], [42.41274, 11.45833]],
                {"bubblingMouseEvents": true, "color": "blue", "dashArray": null, "dashOffset": null, "fill": false, "fillColor": "blue", "fillOpacity": 0.2, "fillRule": "evenodd", "lineCap": "round", "lineJoin": "round", "noClip": false, "opacity": 0.6, "smoothFactor": 1.0, "stroke": true, "weight": 2}
            ).addTo(map_63d61e455c3e84b36b25085182d8594b);


            poly_line_e0e6cd8735272d8eff0bbeab624a3473.bindTooltip(
                `<div>
                     Via Aurelia (Capalbio) | 11.43 km | vero 229.1° | magnetico 225.1° | ubicazione provvisoria
                 </div>`,
                {
  "sticky": true,
}
            );


            var marker_70385609d4e5ea91964b2d5dc53f26a8 = L.marker(
                [42.55381, 11.42693],
                {
}
            ).addTo(map_63d61e455c3e84b36b25085182d8594b);


            var icon_998931dd84f13835ffd91af89012909b = L.AwesomeMarkers.icon(
                {
  "markerColor": "blue",
  "iconColor": "white",
  "icon": "info-sign",
  "prefix": "glyphicon",
  "extraClasses": "fa-rotate-0",
}
            );


        var popup_5aed4a568eae15cc97e76174f2778089 = L.popup({
  "maxWidth": "100%",
});



                var html_568201860496a4ddc20bafdd0e583b60 = $(`<div id="html_568201860496a4ddc20bafdd0e583b60" style="width: 100.0%; height: 100.0%;">Poggio alla Penna (Manciano) | 13.88 km | vero 306.2° | magnetico 302.2° | ubicazione provvisoria</div>`)[0];
                popup_5aed4a568eae15cc97e76174f2778089.setContent(html_568201860496a4ddc20bafdd0e583b60);



        marker_70385609d4e5ea91964b2d5dc53f26a8.bindPopup(popup_5aed4a568eae15cc97e76174f2778089)
        ;




            marker_70385609d4e5ea91964b2d5dc53f26a8.bindTooltip(
                `<div>
                     Poggio alla Penna (Manciano) | 13.88 km | vero 306.2° | magnetico 302.2° | ubicazione provvisoria
                 </div>`,
                {
  "sticky": true,
}
            );


                {
                    const element = marker_70385609d4e5ea91964b2d5dc53f26a8.getElement();
                    if (element) {
                        element.style.width = "";
                        element.style.height = "";
                        element.style.marginLeft = "";
                        element.style.marginTop = "";
                    }
                }
                marker_70385609d4e5ea91964b2d5dc53f26a8.setIcon(icon_998931dd84f13835ffd91af89012909b);


            var poly_line_320fdb7ac32b7d6193f74b5b2d1192bd = L.polyline(
                [[42.48016726767645, 11.563335303045305], [42.55381, 11.42693]],
                {"bubblingMouseEvents": true, "color": "blue", "dashArray": null, "dashOffset": null, "fill": false, "fillColor": "blue", "fillOpacity": 0.2, "fillRule": "evenodd", "lineCap": "round", "lineJoin": "round", "noClip": false, "opacity": 0.6, "smoothFactor": 1.0, "stroke": true, "weight": 2}
            ).addTo(map_63d61e455c3e84b36b25085182d8594b);


            poly_line_320fdb7ac32b7d6193f74b5b2d1192bd.bindTooltip(
                `<div>
                     Poggio alla Penna (Manciano) | 13.88 km | vero 306.2° | magnetico 302.2° | ubicazione provvisoria
                 </div>`,
                {
  "sticky": true,
}
            );


            var marker_80748794d513c7ee4ead28c74ec93f22 = L.marker(
                [42.60033, 11.51807],
                {
}
            ).addTo(map_63d61e455c3e84b36b25085182d8594b);


            var icon_61db8c1e8ac61fbeecece34b6de68f20 = L.AwesomeMarkers.icon(
                {
  "markerColor": "blue",
  "iconColor": "white",
  "icon": "info-sign",
  "prefix": "glyphicon",
  "extraClasses": "fa-rotate-0",
}
            );


        var popup_692d67618e74c1b8f1a68d8e0cd5e1f2 = L.popup({
  "maxWidth": "100%",
});



                var html_3524ecf38d78eca7c4768ffd6ba3389e = $(`<div id="html_3524ecf38d78eca7c4768ffd6ba3389e" style="width: 100.0%; height: 100.0%;">SP159 (Manciano) | 13.86 km | vero 344.4° | magnetico 340.5° | ubicazione provvisoria</div>`)[0];
                popup_692d67618e74c1b8f1a68d8e0cd5e1f2.setContent(html_3524ecf38d78eca7c4768ffd6ba3389e);



        marker_80748794d513c7ee4ead28c74ec93f22.bindPopup(popup_692d67618e74c1b8f1a68d8e0cd5e1f2)
        ;




            marker_80748794d513c7ee4ead28c74ec93f22.bindTooltip(
                `<div>
                     SP159 (Manciano) | 13.86 km | vero 344.4° | magnetico 340.5° | ubicazione provvisoria
                 </div>`,
                {
  "sticky": true,
}
            );


                {
                    const element = marker_80748794d513c7ee4ead28c74ec93f22.getElement();
                    if (element) {
                        element.style.width = "";
                        element.style.height = "";
                        element.style.marginLeft = "";
                        element.style.marginTop = "";
                    }
                }
                marker_80748794d513c7ee4ead28c74ec93f22.setIcon(icon_61db8c1e8ac61fbeecece34b6de68f20);


            var poly_line_00aecec4ef7c866fe3f08e23bb4aac09 = L.polyline(
                [[42.48016726767645, 11.563335303045305], [42.60033, 11.51807]],
                {"bubblingMouseEvents": true, "color": "blue", "dashArray": null, "dashOffset": null, "fill": false, "fillColor": "blue", "fillOpacity": 0.2, "fillRule": "evenodd", "lineCap": "round", "lineJoin": "round", "noClip": false, "opacity": 0.6, "smoothFactor": 1.0, "stroke": true, "weight": 2}
            ).addTo(map_63d61e455c3e84b36b25085182d8594b);


            poly_line_00aecec4ef7c866fe3f08e23bb4aac09.bindTooltip(
                `<div>
                     SP159 (Manciano) | 13.86 km | vero 344.4° | magnetico 340.5° | ubicazione provvisoria
                 </div>`,
                {
  "sticky": true,
}
            );


            var marker_f118c7d60c62dd3dbb76bf06ec9a6fbb = L.marker(
                [42.54624, 11.73093],
                {
}
            ).addTo(map_63d61e455c3e84b36b25085182d8594b);


            var icon_83fac27d13ee9172b9a6204031d40bdb = L.AwesomeMarkers.icon(
                {
  "markerColor": "blue",
  "iconColor": "white",
  "icon": "info-sign",
  "prefix": "glyphicon",
  "extraClasses": "fa-rotate-0",
}
            );


        var popup_c6a1b8e1ca0c102b37ef73e29c26daa4 = L.popup({
  "maxWidth": "100%",
});



                var html_968458adb92dbcf53b302c55bd6c6a72 = $(`<div id="html_968458adb92dbcf53b302c55bd6c6a72" style="width: 100.0%; height: 100.0%;">Campo Sportivo (Farnese) | 15.61 km | vero 61.9° | magnetico 57.9° | ubicazione provvisoria</div>`)[0];
                popup_c6a1b8e1ca0c102b37ef73e29c26daa4.setContent(html_968458adb92dbcf53b302c55bd6c6a72);



        marker_f118c7d60c62dd3dbb76bf06ec9a6fbb.bindPopup(popup_c6a1b8e1ca0c102b37ef73e29c26daa4)
        ;




            marker_f118c7d60c62dd3dbb76bf06ec9a6fbb.bindTooltip(
                `<div>
                     Campo Sportivo (Farnese) | 15.61 km | vero 61.9° | magnetico 57.9° | ubicazione provvisoria
                 </div>`,
                {
  "sticky": true,
}
            );


                {
                    const element = marker_f118c7d60c62dd3dbb76bf06ec9a6fbb.getElement();
                    if (element) {
                        element.style.width = "";
                        element.style.height = "";
                        element.style.marginLeft = "";
                        element.style.marginTop = "";
                    }
                }
                marker_f118c7d60c62dd3dbb76bf06ec9a6fbb.setIcon(icon_83fac27d13ee9172b9a6204031d40bdb);


            var poly_line_557afd85c8f6c2da611ec476fbac3482 = L.polyline(
                [[42.48016726767645, 11.563335303045305], [42.54624, 11.73093]],
                {"bubblingMouseEvents": true, "color": "blue", "dashArray": null, "dashOffset": null, "fill": false, "fillColor": "blue", "fillOpacity": 0.2, "fillRule": "evenodd", "lineCap": "round", "lineJoin": "round", "noClip": false, "opacity": 0.6, "smoothFactor": 1.0, "stroke": true, "weight": 2}
            ).addTo(map_63d61e455c3e84b36b25085182d8594b);


            poly_line_557afd85c8f6c2da611ec476fbac3482.bindTooltip(
                `<div>
                     Campo Sportivo (Farnese) | 15.61 km | vero 61.9° | magnetico 57.9° | ubicazione provvisoria
                 </div>`,
                {
  "sticky": true,
}
            );


            var marker_8a17bf144c6df36d59990647e30a1c6e = L.marker(
                [42.50969, 11.45899],
                {
}
            ).addTo(map_63d61e455c3e84b36b25085182d8594b);


            var icon_560b49939c4e18e94fda0b85a2b0f521 = L.AwesomeMarkers.icon(
                {
  "markerColor": "red",
  "iconColor": "white",
  "icon": "info-sign",
  "prefix": "glyphicon",
  "extraClasses": "fa-rotate-0",
}
            );


        var popup_73747ec219d8ac013f877bef54b64eb5 = L.popup({
  "maxWidth": "100%",
});



                var html_d479f6afcf04b196b613de5a3aecd87c = $(`<div id="html_d479f6afcf04b196b613de5a3aecd87c" style="width: 100.0%; height: 100.0%;">Poggio Greppone (Vodafone) | 9.18 km | vero 291.0° | magnetico 287.0° | ubicazione provvisoria</div>`)[0];
                popup_73747ec219d8ac013f877bef54b64eb5.setContent(html_d479f6afcf04b196b613de5a3aecd87c);



        marker_8a17bf144c6df36d59990647e30a1c6e.bindPopup(popup_73747ec219d8ac013f877bef54b64eb5)
        ;




            marker_8a17bf144c6df36d59990647e30a1c6e.bindTooltip(
                `<div>
                     Poggio Greppone (Vodafone) | 9.18 km | vero 291.0° | magnetico 287.0° | ubicazione provvisoria
                 </div>`,
                {
  "sticky": true,
}
            );


                {
                    const element = marker_8a17bf144c6df36d59990647e30a1c6e.getElement();
                    if (element) {
                        element.style.width = "";
                        element.style.height = "";
                        element.style.marginLeft = "";
                        element.style.marginTop = "";
                    }
                }
                marker_8a17bf144c6df36d59990647e30a1c6e.setIcon(icon_560b49939c4e18e94fda0b85a2b0f521);


            var poly_line_f310aac0e1a9e48712688c8237f34e06 = L.polyline(
                [[42.48016726767645, 11.563335303045305], [42.50969, 11.45899]],
                {"bubblingMouseEvents": true, "color": "red", "dashArray": null, "dashOffset": null, "fill": false, "fillColor": "red", "fillOpacity": 0.2, "fillRule": "evenodd", "lineCap": "round", "lineJoin": "round", "noClip": false, "opacity": 0.6, "smoothFactor": 1.0, "stroke": true, "weight": 2}
            ).addTo(map_63d61e455c3e84b36b25085182d8594b);


            poly_line_f310aac0e1a9e48712688c8237f34e06.bindTooltip(
                `<div>
                     Poggio Greppone (Vodafone) | 9.18 km | vero 291.0° | magnetico 287.0° | ubicazione provvisoria
                 </div>`,
                {
  "sticky": true,
}
            );


            var marker_eaeef6e452a456730ce5fb99d2b29742 = L.marker(
                [42.43929, 11.47969],
                {
}
            ).addTo(map_63d61e455c3e84b36b25085182d8594b);


            var icon_7505773340924fe24216ca4d34fcceea = L.AwesomeMarkers.icon(
                {
  "markerColor": "red",
  "iconColor": "white",
  "icon": "info-sign",
  "prefix": "glyphicon",
  "extraClasses": "fa-rotate-0",
}
            );


        var popup_06d7f180f7324758be40cd71c30975a7 = L.popup({
  "maxWidth": "100%",
});



                var html_1702fe288a1799dbe383d0d9e0c074e8 = $(`<div id="html_1702fe288a1799dbe383d0d9e0c074e8" style="width: 100.0%; height: 100.0%;">Ristorante Il Tortello (Pescia Fiorentina) | 8.24 km | vero 236.6° | magnetico 232.6° | ubicazione provvisoria</div>`)[0];
                popup_06d7f180f7324758be40cd71c30975a7.setContent(html_1702fe288a1799dbe383d0d9e0c074e8);



        marker_eaeef6e452a456730ce5fb99d2b29742.bindPopup(popup_06d7f180f7324758be40cd71c30975a7)
        ;




            marker_eaeef6e452a456730ce5fb99d2b29742.bindTooltip(
                `<div>
                     Ristorante Il Tortello (Pescia Fiorentina) | 8.24 km | vero 236.6° | magnetico 232.6° | ubicazione provvisoria
                 </div>`,
                {
  "sticky": true,
}
            );


                {
                    const element = marker_eaeef6e452a456730ce5fb99d2b29742.getElement();
                    if (element) {
                        element.style.width = "";
                        element.style.height = "";
                        element.style.marginLeft = "";
                        element.style.marginTop = "";
                    }
                }
                marker_eaeef6e452a456730ce5fb99d2b29742.setIcon(icon_7505773340924fe24216ca4d34fcceea);


            var poly_line_4d6292d1f159780b207a0b773a16b4c1 = L.polyline(
                [[42.48016726767645, 11.563335303045305], [42.43929, 11.47969]],
                {"bubblingMouseEvents": true, "color": "red", "dashArray": null, "dashOffset": null, "fill": false, "fillColor": "red", "fillOpacity": 0.2, "fillRule": "evenodd", "lineCap": "round", "lineJoin": "round", "noClip": false, "opacity": 0.6, "smoothFactor": 1.0, "stroke": true, "weight": 2}
            ).addTo(map_63d61e455c3e84b36b25085182d8594b);


            poly_line_4d6292d1f159780b207a0b773a16b4c1.bindTooltip(
                `<div>
                     Ristorante Il Tortello (Pescia Fiorentina) | 8.24 km | vero 236.6° | magnetico 232.6° | ubicazione provvisoria
                 </div>`,
                {
  "sticky": true,
}
            );


            var marker_d69590016b7cc6a6c154c0aa42fec54e = L.marker(
                [42.50776, 11.68825],
                {
}
            ).addTo(map_63d61e455c3e84b36b25085182d8594b);


            var icon_6d82cbdbbc7ad4377301dd22b463de30 = L.AwesomeMarkers.icon(
                {
  "markerColor": "red",
  "iconColor": "white",
  "icon": "info-sign",
  "prefix": "glyphicon",
  "extraClasses": "fa-rotate-0",
}
            );


        var popup_469f83499f0793aa48cce4ba999654ff = L.popup({
  "maxWidth": "100%",
});



                var html_80a263295d47d935896a5c7748efc47c = $(`<div id="html_80a263295d47d935896a5c7748efc47c" style="width: 100.0%; height: 100.0%;">Vepre (Ischia di Castro) | 10.72 km | vero 73.3° | magnetico 69.4° | ubicazione provvisoria</div>`)[0];
                popup_469f83499f0793aa48cce4ba999654ff.setContent(html_80a263295d47d935896a5c7748efc47c);



        marker_d69590016b7cc6a6c154c0aa42fec54e.bindPopup(popup_469f83499f0793aa48cce4ba999654ff)
        ;




            marker_d69590016b7cc6a6c154c0aa42fec54e.bindTooltip(
                `<div>
                     Vepre (Ischia di Castro) | 10.72 km | vero 73.3° | magnetico 69.4° | ubicazione provvisoria
                 </div>`,
                {
  "sticky": true,
}
            );


                {
                    const element = marker_d69590016b7cc6a6c154c0aa42fec54e.getElement();
                    if (element) {
                        element.style.width = "";
                        element.style.height = "";
                        element.style.marginLeft = "";
                        element.style.marginTop = "";
                    }
                }
                marker_d69590016b7cc6a6c154c0aa42fec54e.setIcon(icon_6d82cbdbbc7ad4377301dd22b463de30);


            var poly_line_93270f8765d9362636a39f2bc8321e89 = L.polyline(
                [[42.48016726767645, 11.563335303045305], [42.50776, 11.68825]],
                {"bubblingMouseEvents": true, "color": "red", "dashArray": null, "dashOffset": null, "fill": false, "fillColor": "red", "fillOpacity": 0.2, "fillRule": "evenodd", "lineCap": "round", "lineJoin": "round", "noClip": false, "opacity": 0.6, "smoothFactor": 1.0, "stroke": true, "weight": 2}
            ).addTo(map_63d61e455c3e84b36b25085182d8594b);


            poly_line_93270f8765d9362636a39f2bc8321e89.bindTooltip(
                `<div>
                     Vepre (Ischia di Castro) | 10.72 km | vero 73.3° | magnetico 69.4° | ubicazione provvisoria
                 </div>`,
                {
  "sticky": true,
}
            );


            var marker_6f8ae28725d183b013ac2881353e1dd5 = L.marker(
                [42.39693, 11.53469],
                {
}
            ).addTo(map_63d61e455c3e84b36b25085182d8594b);


            var icon_7403c6c37308aa1ad501b806efd467e1 = L.AwesomeMarkers.icon(
                {
  "markerColor": "red",
  "iconColor": "white",
  "icon": "info-sign",
  "prefix": "glyphicon",
  "extraClasses": "fa-rotate-0",
}
            );


        var popup_fb534df48f36a6cbe65ac3dfcc1448b0 = L.popup({
  "maxWidth": "100%",
});



                var html_3a6efe0021bebc73e0d5cad321450f8d = $(`<div id="html_3a6efe0021bebc73e0d5cad321450f8d" style="width: 100.0%; height: 100.0%;">Montalto di Castro (Vodafone) | 9.54 km | vero 194.3° | magnetico 190.3° | ubicazione provvisoria</div>`)[0];
                popup_fb534df48f36a6cbe65ac3dfcc1448b0.setContent(html_3a6efe0021bebc73e0d5cad321450f8d);



        marker_6f8ae28725d183b013ac2881353e1dd5.bindPopup(popup_fb534df48f36a6cbe65ac3dfcc1448b0)
        ;




            marker_6f8ae28725d183b013ac2881353e1dd5.bindTooltip(
                `<div>
                     Montalto di Castro (Vodafone) | 9.54 km | vero 194.3° | magnetico 190.3° | ubicazione provvisoria
                 </div>`,
                {
  "sticky": true,
}
            );


                {
                    const element = marker_6f8ae28725d183b013ac2881353e1dd5.getElement();
                    if (element) {
                        element.style.width = "";
                        element.style.height = "";
                        element.style.marginLeft = "";
                        element.style.marginTop = "";
                    }
                }
                marker_6f8ae28725d183b013ac2881353e1dd5.setIcon(icon_7403c6c37308aa1ad501b806efd467e1);


            var poly_line_3c5cf280ead16e63318b9b70051e2a10 = L.polyline(
                [[42.48016726767645, 11.563335303045305], [42.39693, 11.53469]],
                {"bubblingMouseEvents": true, "color": "red", "dashArray": null, "dashOffset": null, "fill": false, "fillColor": "red", "fillOpacity": 0.2, "fillRule": "evenodd", "lineCap": "round", "lineJoin": "round", "noClip": false, "opacity": 0.6, "smoothFactor": 1.0, "stroke": true, "weight": 2}
            ).addTo(map_63d61e455c3e84b36b25085182d8594b);


            poly_line_3c5cf280ead16e63318b9b70051e2a10.bindTooltip(
                `<div>
                     Montalto di Castro (Vodafone) | 9.54 km | vero 194.3° | magnetico 190.3° | ubicazione provvisoria
                 </div>`,
                {
  "sticky": true,
}
            );
