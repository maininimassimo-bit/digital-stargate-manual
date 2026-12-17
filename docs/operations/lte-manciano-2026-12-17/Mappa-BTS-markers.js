var map_0391515559ffb4e1107a899f269b4a68 = L.map(
                "map_0391515559ffb4e1107a899f269b4a68",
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





            var tile_layer_7eaf1b91f0956e3e25fcf2b5462e18ae = L.tileLayer(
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


            tile_layer_7eaf1b91f0956e3e25fcf2b5462e18ae.addTo(map_0391515559ffb4e1107a899f269b4a68);


            var marker_49bb79ea23d905e94d4c30fe8a993c70 = L.marker(
                [42.48016726767645, 11.563335303045305],
                {
}
            ).addTo(map_0391515559ffb4e1107a899f269b4a68);


            var icon_6ca51aa56a623c52c90669cad8e99a62 = L.AwesomeMarkers.icon(
                {
  "markerColor": "green",
  "iconColor": "white",
  "icon": "home",
  "prefix": "glyphicon",
  "extraClasses": "fa-rotate-0",
}
            );


        var popup_024daa4570222d6a917a46cce6524732 = L.popup({
  "maxWidth": "100%",
});



                var html_320a973741b80fca44415a36fd1104b4 = $(`<div id="html_320a973741b80fca44415a36fd1104b4" style="width: 100.0%; height: 100.0%;">Quota terreno DEM circa 152-153 m</div>`)[0];
                popup_024daa4570222d6a917a46cce6524732.setContent(html_320a973741b80fca44415a36fd1104b4);



        marker_49bb79ea23d905e94d4c30fe8a993c70.bindPopup(popup_024daa4570222d6a917a46cce6524732)
        ;




            marker_49bb79ea23d905e94d4c30fe8a993c70.bindTooltip(
                `<div>
                     Cupola - WGS84
                 </div>`,
                {
  "sticky": true,
}
            );


                {
                    const element = marker_49bb79ea23d905e94d4c30fe8a993c70.getElement();
                    if (element) {
                        element.style.width = "";
                        element.style.height = "";
                        element.style.marginLeft = "";
                        element.style.marginTop = "";
                    }
                }
                marker_49bb79ea23d905e94d4c30fe8a993c70.setIcon(icon_6ca51aa56a623c52c90669cad8e99a62);


            var marker_53255101eb084fc2f1d6cd2f7fc2c8f0 = L.marker(
                [42.34449, 11.60975],
                {
}
            ).addTo(map_0391515559ffb4e1107a899f269b4a68);


            var icon_ed0ca00b794d7e3b7bddb2520ef331de = L.AwesomeMarkers.icon(
                {
  "markerColor": "blue",
  "iconColor": "white",
  "icon": "info-sign",
  "prefix": "glyphicon",
  "extraClasses": "fa-rotate-0",
}
            );


        var popup_06c794e1492fad91c84cde164f6d2f12 = L.popup({
  "maxWidth": "100%",
});



                var html_edb2fc184f9ca7146be1c4896ea329aa = $(`<div id="html_edb2fc184f9ca7146be1c4896ea329aa" style="width: 100.0%; height: 100.0%;">Str. della Macchia | 15.55 km | vero 165.8° | magnetico 161.8° | ubicazione provvisoria</div>`)[0];
                popup_06c794e1492fad91c84cde164f6d2f12.setContent(html_edb2fc184f9ca7146be1c4896ea329aa);



        marker_53255101eb084fc2f1d6cd2f7fc2c8f0.bindPopup(popup_06c794e1492fad91c84cde164f6d2f12)
        ;




            marker_53255101eb084fc2f1d6cd2f7fc2c8f0.bindTooltip(
                `<div>
                     Str. della Macchia | 15.55 km | vero 165.8° | magnetico 161.8° | ubicazione provvisoria
                 </div>`,
                {
  "sticky": true,
}
            );


                {
                    const element = marker_53255101eb084fc2f1d6cd2f7fc2c8f0.getElement();
                    if (element) {
                        element.style.width = "";
                        element.style.height = "";
                        element.style.marginLeft = "";
                        element.style.marginTop = "";
                    }
                }
                marker_53255101eb084fc2f1d6cd2f7fc2c8f0.setIcon(icon_ed0ca00b794d7e3b7bddb2520ef331de);


            var poly_line_fa5f8bc0ca0a399fde6d615dc3693227 = L.polyline(
                [[42.48016726767645, 11.563335303045305], [42.34449, 11.60975]],
                {"bubblingMouseEvents": true, "color": "blue", "dashArray": null, "dashOffset": null, "fill": false, "fillColor": "blue", "fillOpacity": 0.2, "fillRule": "evenodd", "lineCap": "round", "lineJoin": "round", "noClip": false, "opacity": 0.6, "smoothFactor": 1.0, "stroke": true, "weight": 2}
            ).addTo(map_0391515559ffb4e1107a899f269b4a68);


            poly_line_fa5f8bc0ca0a399fde6d615dc3693227.bindTooltip(
                `<div>
                     Str. della Macchia | 15.55 km | vero 165.8° | magnetico 161.8° | ubicazione provvisoria
                 </div>`,
                {
  "sticky": true,
}
            );


            var marker_339ff059c74a5c47b5e928d9dbdf5ced = L.marker(
                [42.34252, 11.61552],
                {
}
            ).addTo(map_0391515559ffb4e1107a899f269b4a68);


            var icon_25482b9bbe244fcf314916cac8e7ea49 = L.AwesomeMarkers.icon(
                {
  "markerColor": "blue",
  "iconColor": "white",
  "icon": "info-sign",
  "prefix": "glyphicon",
  "extraClasses": "fa-rotate-0",
}
            );


        var popup_36981a44d987bdf4cb88ee9a47170153 = L.popup({
  "maxWidth": "100%",
});



                var html_3e16ffca7ca873166c7e19e537e38324 = $(`<div id="html_3e16ffca7ca873166c7e19e537e38324" style="width: 100.0%; height: 100.0%;">Via Aurelia | 15.88 km | vero 164.3° | magnetico 160.3° | ubicazione provvisoria</div>`)[0];
                popup_36981a44d987bdf4cb88ee9a47170153.setContent(html_3e16ffca7ca873166c7e19e537e38324);



        marker_339ff059c74a5c47b5e928d9dbdf5ced.bindPopup(popup_36981a44d987bdf4cb88ee9a47170153)
        ;




            marker_339ff059c74a5c47b5e928d9dbdf5ced.bindTooltip(
                `<div>
                     Via Aurelia | 15.88 km | vero 164.3° | magnetico 160.3° | ubicazione provvisoria
                 </div>`,
                {
  "sticky": true,
}
            );


                {
                    const element = marker_339ff059c74a5c47b5e928d9dbdf5ced.getElement();
                    if (element) {
                        element.style.width = "";
                        element.style.height = "";
                        element.style.marginLeft = "";
                        element.style.marginTop = "";
                    }
                }
                marker_339ff059c74a5c47b5e928d9dbdf5ced.setIcon(icon_25482b9bbe244fcf314916cac8e7ea49);


            var poly_line_3ce8e60f13f2452a856a28db5d41e529 = L.polyline(
                [[42.48016726767645, 11.563335303045305], [42.34252, 11.61552]],
                {"bubblingMouseEvents": true, "color": "blue", "dashArray": null, "dashOffset": null, "fill": false, "fillColor": "blue", "fillOpacity": 0.2, "fillRule": "evenodd", "lineCap": "round", "lineJoin": "round", "noClip": false, "opacity": 0.6, "smoothFactor": 1.0, "stroke": true, "weight": 2}
            ).addTo(map_0391515559ffb4e1107a899f269b4a68);


            poly_line_3ce8e60f13f2452a856a28db5d41e529.bindTooltip(
                `<div>
                     Via Aurelia | 15.88 km | vero 164.3° | magnetico 160.3° | ubicazione provvisoria
                 </div>`,
                {
  "sticky": true,
}
            );


            var marker_564d5846fb5c36bbf8bdd61ee8df4152 = L.marker(
                [42.34539, 11.61909],
                {
}
            ).addTo(map_0391515559ffb4e1107a899f269b4a68);


            var icon_d7461848c2292c629303af181851bd32 = L.AwesomeMarkers.icon(
                {
  "markerColor": "red",
  "iconColor": "white",
  "icon": "info-sign",
  "prefix": "glyphicon",
  "extraClasses": "fa-rotate-0",
}
            );


        var popup_4c59c9eb7714e1f7f98301d2e76aac78 = L.popup({
  "maxWidth": "100%",
});



                var html_1305da5d17d1b69f1d027bffa1b5df4a = $(`<div id="html_1305da5d17d1b69f1d027bffa1b5df4a" style="width: 100.0%; height: 100.0%;">Torre Acquedotto | 15.66 km | vero 162.9° | magnetico 159.0° | ubicazione provvisoria</div>`)[0];
                popup_4c59c9eb7714e1f7f98301d2e76aac78.setContent(html_1305da5d17d1b69f1d027bffa1b5df4a);



        marker_564d5846fb5c36bbf8bdd61ee8df4152.bindPopup(popup_4c59c9eb7714e1f7f98301d2e76aac78)
        ;




            marker_564d5846fb5c36bbf8bdd61ee8df4152.bindTooltip(
                `<div>
                     Torre Acquedotto | 15.66 km | vero 162.9° | magnetico 159.0° | ubicazione provvisoria
                 </div>`,
                {
  "sticky": true,
}
            );


                {
                    const element = marker_564d5846fb5c36bbf8bdd61ee8df4152.getElement();
                    if (element) {
                        element.style.width = "";
                        element.style.height = "";
                        element.style.marginLeft = "";
                        element.style.marginTop = "";
                    }
                }
                marker_564d5846fb5c36bbf8bdd61ee8df4152.setIcon(icon_d7461848c2292c629303af181851bd32);


            var poly_line_9a3a93885b800e7ce62424c52830b821 = L.polyline(
                [[42.48016726767645, 11.563335303045305], [42.34539, 11.61909]],
                {"bubblingMouseEvents": true, "color": "red", "dashArray": null, "dashOffset": null, "fill": false, "fillColor": "red", "fillOpacity": 0.2, "fillRule": "evenodd", "lineCap": "round", "lineJoin": "round", "noClip": false, "opacity": 0.6, "smoothFactor": 1.0, "stroke": true, "weight": 2}
            ).addTo(map_0391515559ffb4e1107a899f269b4a68);


            poly_line_9a3a93885b800e7ce62424c52830b821.bindTooltip(
                `<div>
                     Torre Acquedotto | 15.66 km | vero 162.9° | magnetico 159.0° | ubicazione provvisoria
                 </div>`,
                {
  "sticky": true,
}
            );


            var marker_d358d14668e006586bcad2a414ca0137 = L.marker(
                [42.29538, 11.63406],
                {
}
            ).addTo(map_0391515559ffb4e1107a899f269b4a68);


            var icon_979afb2dcbe548630e5d47fab99be246 = L.AwesomeMarkers.icon(
                {
  "markerColor": "blue",
  "iconColor": "white",
  "icon": "info-sign",
  "prefix": "glyphicon",
  "extraClasses": "fa-rotate-0",
}
            );


        var popup_3f86f534ec6d4ab9e7afb96108e53bc9 = L.popup({
  "maxWidth": "100%",
});



                var html_531b4b2ab4b10f7810c5ac84ff6f01b8 = $(`<div id="html_531b4b2ab4b10f7810c5ac84ff6f01b8" style="width: 100.0%; height: 100.0%;">Campeggio Riva dei Tarquini | 21.34 km | vero 164.1° | magnetico 160.2° | ubicazione provvisoria</div>`)[0];
                popup_3f86f534ec6d4ab9e7afb96108e53bc9.setContent(html_531b4b2ab4b10f7810c5ac84ff6f01b8);



        marker_d358d14668e006586bcad2a414ca0137.bindPopup(popup_3f86f534ec6d4ab9e7afb96108e53bc9)
        ;




            marker_d358d14668e006586bcad2a414ca0137.bindTooltip(
                `<div>
                     Campeggio Riva dei Tarquini | 21.34 km | vero 164.1° | magnetico 160.2° | ubicazione provvisoria
                 </div>`,
                {
  "sticky": true,
}
            );


                {
                    const element = marker_d358d14668e006586bcad2a414ca0137.getElement();
                    if (element) {
                        element.style.width = "";
                        element.style.height = "";
                        element.style.marginLeft = "";
                        element.style.marginTop = "";
                    }
                }
                marker_d358d14668e006586bcad2a414ca0137.setIcon(icon_979afb2dcbe548630e5d47fab99be246);


            var poly_line_64e1390dcb971e01244bbb1574924c97 = L.polyline(
                [[42.48016726767645, 11.563335303045305], [42.29538, 11.63406]],
                {"bubblingMouseEvents": true, "color": "blue", "dashArray": null, "dashOffset": null, "fill": false, "fillColor": "blue", "fillOpacity": 0.2, "fillRule": "evenodd", "lineCap": "round", "lineJoin": "round", "noClip": false, "opacity": 0.6, "smoothFactor": 1.0, "stroke": true, "weight": 2}
            ).addTo(map_0391515559ffb4e1107a899f269b4a68);


            poly_line_64e1390dcb971e01244bbb1574924c97.bindTooltip(
                `<div>
                     Campeggio Riva dei Tarquini | 21.34 km | vero 164.1° | magnetico 160.2° | ubicazione provvisoria
                 </div>`,
                {
  "sticky": true,
}
            );


            var marker_1923ae54b47530c7bc67c04103eb148b = L.marker(
                [42.31646, 11.63707],
                {
}
            ).addTo(map_0391515559ffb4e1107a899f269b4a68);


            var icon_e4001e2ce1f6ac84a6f9ad6e3fc47416 = L.AwesomeMarkers.icon(
                {
  "markerColor": "blue",
  "iconColor": "white",
  "icon": "info-sign",
  "prefix": "glyphicon",
  "extraClasses": "fa-rotate-0",
}
            );


        var popup_9d3bac4f6adda3258b89b0808bcd17c0 = L.popup({
  "maxWidth": "100%",
});



                var html_7a68f8492b605c9db6027057ab810169 = $(`<div id="html_7a68f8492b605c9db6027057ab810169" style="width: 100.0%; height: 100.0%;">Str. Murelle Montalto | 19.17 km | vero 161.5° | magnetico 157.5° | ubicazione provvisoria</div>`)[0];
                popup_9d3bac4f6adda3258b89b0808bcd17c0.setContent(html_7a68f8492b605c9db6027057ab810169);



        marker_1923ae54b47530c7bc67c04103eb148b.bindPopup(popup_9d3bac4f6adda3258b89b0808bcd17c0)
        ;




            marker_1923ae54b47530c7bc67c04103eb148b.bindTooltip(
                `<div>
                     Str. Murelle Montalto | 19.17 km | vero 161.5° | magnetico 157.5° | ubicazione provvisoria
                 </div>`,
                {
  "sticky": true,
}
            );


                {
                    const element = marker_1923ae54b47530c7bc67c04103eb148b.getElement();
                    if (element) {
                        element.style.width = "";
                        element.style.height = "";
                        element.style.marginLeft = "";
                        element.style.marginTop = "";
                    }
                }
                marker_1923ae54b47530c7bc67c04103eb148b.setIcon(icon_e4001e2ce1f6ac84a6f9ad6e3fc47416);


            var poly_line_9ce093dd93f1fbcbe86aa42a5b419185 = L.polyline(
                [[42.48016726767645, 11.563335303045305], [42.31646, 11.63707]],
                {"bubblingMouseEvents": true, "color": "blue", "dashArray": null, "dashOffset": null, "fill": false, "fillColor": "blue", "fillOpacity": 0.2, "fillRule": "evenodd", "lineCap": "round", "lineJoin": "round", "noClip": false, "opacity": 0.6, "smoothFactor": 1.0, "stroke": true, "weight": 2}
            ).addTo(map_0391515559ffb4e1107a899f269b4a68);


            poly_line_9ce093dd93f1fbcbe86aa42a5b419185.bindTooltip(
                `<div>
                     Str. Murelle Montalto | 19.17 km | vero 161.5° | magnetico 157.5° | ubicazione provvisoria
                 </div>`,
                {
  "sticky": true,
}
            );


            var marker_c2249e7bd77470f10044f5c32f735a66 = L.marker(
                [42.3449, 11.6229],
                {
}
            ).addTo(map_0391515559ffb4e1107a899f269b4a68);


            var icon_b60c07daa528990c15595471854a0f45 = L.AwesomeMarkers.icon(
                {
  "markerColor": "orange",
  "iconColor": "white",
  "icon": "info-sign",
  "prefix": "glyphicon",
  "extraClasses": "fa-rotate-0",
}
            );


        var popup_9e743fa648d23659e42700c970b1d7aa = L.popup({
  "maxWidth": "100%",
});



                var html_f62b6991f8984fb5d7e1dfb8e4b3a486 = $(`<div id="html_f62b6991f8984fb5d7e1dfb8e4b3a486" style="width: 100.0%; height: 100.0%;">eNodeB 320080 (stima OpenCellID cella settore 0) | 15.81 km | vero 161.9° | magnetico 157.9° | ubicazione provvisoria</div>`)[0];
                popup_9e743fa648d23659e42700c970b1d7aa.setContent(html_f62b6991f8984fb5d7e1dfb8e4b3a486);



        marker_c2249e7bd77470f10044f5c32f735a66.bindPopup(popup_9e743fa648d23659e42700c970b1d7aa)
        ;




            marker_c2249e7bd77470f10044f5c32f735a66.bindTooltip(
                `<div>
                     eNodeB 320080 (stima OpenCellID cella settore 0) | 15.81 km | vero 161.9° | magnetico 157.9° | ubicazione provvisoria
                 </div>`,
                {
  "sticky": true,
}
            );


                {
                    const element = marker_c2249e7bd77470f10044f5c32f735a66.getElement();
                    if (element) {
                        element.style.width = "";
                        element.style.height = "";
                        element.style.marginLeft = "";
                        element.style.marginTop = "";
                    }
                }
                marker_c2249e7bd77470f10044f5c32f735a66.setIcon(icon_b60c07daa528990c15595471854a0f45);


            var poly_line_1735bc666c881ceccdc8d0b1102b1a6f = L.polyline(
                [[42.48016726767645, 11.563335303045305], [42.3449, 11.6229]],
                {"bubblingMouseEvents": true, "color": "orange", "dashArray": null, "dashOffset": null, "fill": false, "fillColor": "orange", "fillOpacity": 0.2, "fillRule": "evenodd", "lineCap": "round", "lineJoin": "round", "noClip": false, "opacity": 0.6, "smoothFactor": 1.0, "stroke": true, "weight": 2}
            ).addTo(map_0391515559ffb4e1107a899f269b4a68);


            poly_line_1735bc666c881ceccdc8d0b1102b1a6f.bindTooltip(
                `<div>
                     eNodeB 320080 (stima OpenCellID cella settore 0) | 15.81 km | vero 161.9° | magnetico 157.9° | ubicazione provvisoria
                 </div>`,
                {
  "sticky": true,
}
            );


            var marker_60191ee846983a8cc9dabbc2521c79eb = L.marker(
                [42.3011, 11.6327],
                {
}
            ).addTo(map_0391515559ffb4e1107a899f269b4a68);


            var icon_405c4227ac2c7464da21ad5d8c2885f4 = L.AwesomeMarkers.icon(
                {
  "markerColor": "orange",
  "iconColor": "white",
  "icon": "info-sign",
  "prefix": "glyphicon",
  "extraClasses": "fa-rotate-0",
}
            );


        var popup_769d23207320f856b8cc65f1e0e75e0d = L.popup({
  "maxWidth": "100%",
});



                var html_8d54a0ae1a7364bbc6c624d98474a0eb = $(`<div id="html_8d54a0ae1a7364bbc6c624d98474a0eb" style="width: 100.0%; height: 100.0%;">eNodeB 320310 (stima OpenCellID cella settore 0) | 20.69 km | vero 164.0° | magnetico 160.0° | ubicazione provvisoria</div>`)[0];
                popup_769d23207320f856b8cc65f1e0e75e0d.setContent(html_8d54a0ae1a7364bbc6c624d98474a0eb);



        marker_60191ee846983a8cc9dabbc2521c79eb.bindPopup(popup_769d23207320f856b8cc65f1e0e75e0d)
        ;




            marker_60191ee846983a8cc9dabbc2521c79eb.bindTooltip(
                `<div>
                     eNodeB 320310 (stima OpenCellID cella settore 0) | 20.69 km | vero 164.0° | magnetico 160.0° | ubicazione provvisoria
                 </div>`,
                {
  "sticky": true,
}
            );


                {
                    const element = marker_60191ee846983a8cc9dabbc2521c79eb.getElement();
                    if (element) {
                        element.style.width = "";
                        element.style.height = "";
                        element.style.marginLeft = "";
                        element.style.marginTop = "";
                    }
                }
                marker_60191ee846983a8cc9dabbc2521c79eb.setIcon(icon_405c4227ac2c7464da21ad5d8c2885f4);


            var poly_line_4783d5e72fc9d3652131b096659e6bed = L.polyline(
                [[42.48016726767645, 11.563335303045305], [42.3011, 11.6327]],
                {"bubblingMouseEvents": true, "color": "orange", "dashArray": null, "dashOffset": null, "fill": false, "fillColor": "orange", "fillOpacity": 0.2, "fillRule": "evenodd", "lineCap": "round", "lineJoin": "round", "noClip": false, "opacity": 0.6, "smoothFactor": 1.0, "stroke": true, "weight": 2}
            ).addTo(map_0391515559ffb4e1107a899f269b4a68);


            poly_line_4783d5e72fc9d3652131b096659e6bed.bindTooltip(
                `<div>
                     eNodeB 320310 (stima OpenCellID cella settore 0) | 20.69 km | vero 164.0° | magnetico 160.0° | ubicazione provvisoria
                 </div>`,
                {
  "sticky": true,
}
            );


            var marker_c3ca13a55a98c2fe7de93ed19d8367ef = L.marker(
                [42.50968, 11.4589],
                {
}
            ).addTo(map_0391515559ffb4e1107a899f269b4a68);


            var icon_8f0365b62f88fc74380f4fa92fd0f3f8 = L.AwesomeMarkers.icon(
                {
  "markerColor": "blue",
  "iconColor": "white",
  "icon": "info-sign",
  "prefix": "glyphicon",
  "extraClasses": "fa-rotate-0",
}
            );


        var popup_f0e625e7388c899deee1ad6a895f4b88 = L.popup({
  "maxWidth": "100%",
});



                var html_92b84fecd7591ee41d1bdee548dee2fa = $(`<div id="html_92b84fecd7591ee41d1bdee548dee2fa" style="width: 100.0%; height: 100.0%;">Poggio Greppone (Manciano) | 9.19 km | vero 290.9° | magnetico 287.0° | ubicazione provvisoria</div>`)[0];
                popup_f0e625e7388c899deee1ad6a895f4b88.setContent(html_92b84fecd7591ee41d1bdee548dee2fa);



        marker_c3ca13a55a98c2fe7de93ed19d8367ef.bindPopup(popup_f0e625e7388c899deee1ad6a895f4b88)
        ;




            marker_c3ca13a55a98c2fe7de93ed19d8367ef.bindTooltip(
                `<div>
                     Poggio Greppone (Manciano) | 9.19 km | vero 290.9° | magnetico 287.0° | ubicazione provvisoria
                 </div>`,
                {
  "sticky": true,
}
            );


                {
                    const element = marker_c3ca13a55a98c2fe7de93ed19d8367ef.getElement();
                    if (element) {
                        element.style.width = "";
                        element.style.height = "";
                        element.style.marginLeft = "";
                        element.style.marginTop = "";
                    }
                }
                marker_c3ca13a55a98c2fe7de93ed19d8367ef.setIcon(icon_8f0365b62f88fc74380f4fa92fd0f3f8);


            var poly_line_3452de7ea5e84dce2e2b77d76a3a9221 = L.polyline(
                [[42.48016726767645, 11.563335303045305], [42.50968, 11.4589]],
                {"bubblingMouseEvents": true, "color": "blue", "dashArray": null, "dashOffset": null, "fill": false, "fillColor": "blue", "fillOpacity": 0.2, "fillRule": "evenodd", "lineCap": "round", "lineJoin": "round", "noClip": false, "opacity": 0.6, "smoothFactor": 1.0, "stroke": true, "weight": 2}
            ).addTo(map_0391515559ffb4e1107a899f269b4a68);


            poly_line_3452de7ea5e84dce2e2b77d76a3a9221.bindTooltip(
                `<div>
                     Poggio Greppone (Manciano) | 9.19 km | vero 290.9° | magnetico 287.0° | ubicazione provvisoria
                 </div>`,
                {
  "sticky": true,
}
            );


            var marker_c0f78ba6dfe1185ed1a375ee7239be74 = L.marker(
                [42.39611, 11.53823],
                {
}
            ).addTo(map_0391515559ffb4e1107a899f269b4a68);


            var icon_63caa0a6d08ff190f91497ad5e387f46 = L.AwesomeMarkers.icon(
                {
  "markerColor": "blue",
  "iconColor": "white",
  "icon": "info-sign",
  "prefix": "glyphicon",
  "extraClasses": "fa-rotate-0",
}
            );


        var popup_f483cc30f82c708624595153b2b79f7b = L.popup({
  "maxWidth": "100%",
});



                var html_a35c80d4440790be08a8c6ea56c4fff6 = $(`<div id="html_a35c80d4440790be08a8c6ea56c4fff6" style="width: 100.0%; height: 100.0%;">Le Memorie (Montalto di Castro) | 9.56 km | vero 192.5° | magnetico 188.5° | ubicazione provvisoria</div>`)[0];
                popup_f483cc30f82c708624595153b2b79f7b.setContent(html_a35c80d4440790be08a8c6ea56c4fff6);



        marker_c0f78ba6dfe1185ed1a375ee7239be74.bindPopup(popup_f483cc30f82c708624595153b2b79f7b)
        ;




            marker_c0f78ba6dfe1185ed1a375ee7239be74.bindTooltip(
                `<div>
                     Le Memorie (Montalto di Castro) | 9.56 km | vero 192.5° | magnetico 188.5° | ubicazione provvisoria
                 </div>`,
                {
  "sticky": true,
}
            );


                {
                    const element = marker_c0f78ba6dfe1185ed1a375ee7239be74.getElement();
                    if (element) {
                        element.style.width = "";
                        element.style.height = "";
                        element.style.marginLeft = "";
                        element.style.marginTop = "";
                    }
                }
                marker_c0f78ba6dfe1185ed1a375ee7239be74.setIcon(icon_63caa0a6d08ff190f91497ad5e387f46);


            var poly_line_94546d5c710055d9c0c5107f875d713a = L.polyline(
                [[42.48016726767645, 11.563335303045305], [42.39611, 11.53823]],
                {"bubblingMouseEvents": true, "color": "blue", "dashArray": null, "dashOffset": null, "fill": false, "fillColor": "blue", "fillOpacity": 0.2, "fillRule": "evenodd", "lineCap": "round", "lineJoin": "round", "noClip": false, "opacity": 0.6, "smoothFactor": 1.0, "stroke": true, "weight": 2}
            ).addTo(map_0391515559ffb4e1107a899f269b4a68);


            poly_line_94546d5c710055d9c0c5107f875d713a.bindTooltip(
                `<div>
                     Le Memorie (Montalto di Castro) | 9.56 km | vero 192.5° | magnetico 188.5° | ubicazione provvisoria
                 </div>`,
                {
  "sticky": true,
}
            );


            var marker_b13a1ccbdb677f49149a33a3d309ac55 = L.marker(
                [42.39559, 11.49558],
                {
}
            ).addTo(map_0391515559ffb4e1107a899f269b4a68);


            var icon_0d2322d30fa2028c02bbc3c982970d95 = L.AwesomeMarkers.icon(
                {
  "markerColor": "blue",
  "iconColor": "white",
  "icon": "info-sign",
  "prefix": "glyphicon",
  "extraClasses": "fa-rotate-0",
}
            );


        var popup_9027d4504cae1543e665142cb67c00cb = L.popup({
  "maxWidth": "100%",
});



                var html_7acd421a3181bbe03871606cf0ee97b4 = $(`<div id="html_7acd421a3181bbe03871606cf0ee97b4" style="width: 100.0%; height: 100.0%;">Via dei Glicini (Pescia Romana) | 10.92 km | vero 210.7° | magnetico 206.7° | ubicazione provvisoria</div>`)[0];
                popup_9027d4504cae1543e665142cb67c00cb.setContent(html_7acd421a3181bbe03871606cf0ee97b4);



        marker_b13a1ccbdb677f49149a33a3d309ac55.bindPopup(popup_9027d4504cae1543e665142cb67c00cb)
        ;




            marker_b13a1ccbdb677f49149a33a3d309ac55.bindTooltip(
                `<div>
                     Via dei Glicini (Pescia Romana) | 10.92 km | vero 210.7° | magnetico 206.7° | ubicazione provvisoria
                 </div>`,
                {
  "sticky": true,
}
            );


                {
                    const element = marker_b13a1ccbdb677f49149a33a3d309ac55.getElement();
                    if (element) {
                        element.style.width = "";
                        element.style.height = "";
                        element.style.marginLeft = "";
                        element.style.marginTop = "";
                    }
                }
                marker_b13a1ccbdb677f49149a33a3d309ac55.setIcon(icon_0d2322d30fa2028c02bbc3c982970d95);


            var poly_line_6347f93a820d78e37510f47d8952bf81 = L.polyline(
                [[42.48016726767645, 11.563335303045305], [42.39559, 11.49558]],
                {"bubblingMouseEvents": true, "color": "blue", "dashArray": null, "dashOffset": null, "fill": false, "fillColor": "blue", "fillOpacity": 0.2, "fillRule": "evenodd", "lineCap": "round", "lineJoin": "round", "noClip": false, "opacity": 0.6, "smoothFactor": 1.0, "stroke": true, "weight": 2}
            ).addTo(map_0391515559ffb4e1107a899f269b4a68);


            poly_line_6347f93a820d78e37510f47d8952bf81.bindTooltip(
                `<div>
                     Via dei Glicini (Pescia Romana) | 10.92 km | vero 210.7° | magnetico 206.7° | ubicazione provvisoria
                 </div>`,
                {
  "sticky": true,
}
            );


            var marker_0b4105411595b6d96cb9ec09eca21a3d = L.marker(
                [42.41274, 11.45833],
                {
}
            ).addTo(map_0391515559ffb4e1107a899f269b4a68);


            var icon_cb20758035ffa33b9a0ec0820d449093 = L.AwesomeMarkers.icon(
                {
  "markerColor": "blue",
  "iconColor": "white",
  "icon": "info-sign",
  "prefix": "glyphicon",
  "extraClasses": "fa-rotate-0",
}
            );


        var popup_183dab5c361c4cb9c6045d6bfb7c53a4 = L.popup({
  "maxWidth": "100%",
});



                var html_790ccefd94a607c6699ac6f35e7cf19a = $(`<div id="html_790ccefd94a607c6699ac6f35e7cf19a" style="width: 100.0%; height: 100.0%;">Via Aurelia (Capalbio) | 11.43 km | vero 229.1° | magnetico 225.1° | ubicazione provvisoria</div>`)[0];
                popup_183dab5c361c4cb9c6045d6bfb7c53a4.setContent(html_790ccefd94a607c6699ac6f35e7cf19a);



        marker_0b4105411595b6d96cb9ec09eca21a3d.bindPopup(popup_183dab5c361c4cb9c6045d6bfb7c53a4)
        ;




            marker_0b4105411595b6d96cb9ec09eca21a3d.bindTooltip(
                `<div>
                     Via Aurelia (Capalbio) | 11.43 km | vero 229.1° | magnetico 225.1° | ubicazione provvisoria
                 </div>`,
                {
  "sticky": true,
}
            );


                {
                    const element = marker_0b4105411595b6d96cb9ec09eca21a3d.getElement();
                    if (element) {
                        element.style.width = "";
                        element.style.height = "";
                        element.style.marginLeft = "";
                        element.style.marginTop = "";
                    }
                }
                marker_0b4105411595b6d96cb9ec09eca21a3d.setIcon(icon_cb20758035ffa33b9a0ec0820d449093);


            var poly_line_2a788cd223295cc3ddc4d48a342ba234 = L.polyline(
                [[42.48016726767645, 11.563335303045305], [42.41274, 11.45833]],
                {"bubblingMouseEvents": true, "color": "blue", "dashArray": null, "dashOffset": null, "fill": false, "fillColor": "blue", "fillOpacity": 0.2, "fillRule": "evenodd", "lineCap": "round", "lineJoin": "round", "noClip": false, "opacity": 0.6, "smoothFactor": 1.0, "stroke": true, "weight": 2}
            ).addTo(map_0391515559ffb4e1107a899f269b4a68);


            poly_line_2a788cd223295cc3ddc4d48a342ba234.bindTooltip(
                `<div>
                     Via Aurelia (Capalbio) | 11.43 km | vero 229.1° | magnetico 225.1° | ubicazione provvisoria
                 </div>`,
                {
  "sticky": true,
}
            );


            var marker_d06f1c0fa384e3f03326c867c4d0fbd1 = L.marker(
                [42.55381, 11.42693],
                {
}
            ).addTo(map_0391515559ffb4e1107a899f269b4a68);


            var icon_3d86de620e837306dd836095ad47b0c1 = L.AwesomeMarkers.icon(
                {
  "markerColor": "blue",
  "iconColor": "white",
  "icon": "info-sign",
  "prefix": "glyphicon",
  "extraClasses": "fa-rotate-0",
}
            );


        var popup_56d4e171803bf4e2b0864d567ab165fc = L.popup({
  "maxWidth": "100%",
});



                var html_e2706e337ec6b63ed16eb62dbd2de016 = $(`<div id="html_e2706e337ec6b63ed16eb62dbd2de016" style="width: 100.0%; height: 100.0%;">Poggio alla Penna (Manciano) | 13.88 km | vero 306.2° | magnetico 302.2° | ubicazione provvisoria</div>`)[0];
                popup_56d4e171803bf4e2b0864d567ab165fc.setContent(html_e2706e337ec6b63ed16eb62dbd2de016);



        marker_d06f1c0fa384e3f03326c867c4d0fbd1.bindPopup(popup_56d4e171803bf4e2b0864d567ab165fc)
        ;




            marker_d06f1c0fa384e3f03326c867c4d0fbd1.bindTooltip(
                `<div>
                     Poggio alla Penna (Manciano) | 13.88 km | vero 306.2° | magnetico 302.2° | ubicazione provvisoria
                 </div>`,
                {
  "sticky": true,
}
            );


                {
                    const element = marker_d06f1c0fa384e3f03326c867c4d0fbd1.getElement();
                    if (element) {
                        element.style.width = "";
                        element.style.height = "";
                        element.style.marginLeft = "";
                        element.style.marginTop = "";
                    }
                }
                marker_d06f1c0fa384e3f03326c867c4d0fbd1.setIcon(icon_3d86de620e837306dd836095ad47b0c1);


            var poly_line_53ec2e6d3e7cd9f1d833481bc988b85d = L.polyline(
                [[42.48016726767645, 11.563335303045305], [42.55381, 11.42693]],
                {"bubblingMouseEvents": true, "color": "blue", "dashArray": null, "dashOffset": null, "fill": false, "fillColor": "blue", "fillOpacity": 0.2, "fillRule": "evenodd", "lineCap": "round", "lineJoin": "round", "noClip": false, "opacity": 0.6, "smoothFactor": 1.0, "stroke": true, "weight": 2}
            ).addTo(map_0391515559ffb4e1107a899f269b4a68);


            poly_line_53ec2e6d3e7cd9f1d833481bc988b85d.bindTooltip(
                `<div>
                     Poggio alla Penna (Manciano) | 13.88 km | vero 306.2° | magnetico 302.2° | ubicazione provvisoria
                 </div>`,
                {
  "sticky": true,
}
            );


            var marker_24d524439a2ebef8b06a1f936753ff6f = L.marker(
                [42.60033, 11.51807],
                {
}
            ).addTo(map_0391515559ffb4e1107a899f269b4a68);


            var icon_8a4a2b8f72e5dc98d912d5877c97d2bd = L.AwesomeMarkers.icon(
                {
  "markerColor": "blue",
  "iconColor": "white",
  "icon": "info-sign",
  "prefix": "glyphicon",
  "extraClasses": "fa-rotate-0",
}
            );


        var popup_68cef00b426d42697c66e27b0f8b4f22 = L.popup({
  "maxWidth": "100%",
});



                var html_8034398df706b108930c95b820410040 = $(`<div id="html_8034398df706b108930c95b820410040" style="width: 100.0%; height: 100.0%;">SP159 (Manciano) | 13.86 km | vero 344.4° | magnetico 340.5° | ubicazione provvisoria</div>`)[0];
                popup_68cef00b426d42697c66e27b0f8b4f22.setContent(html_8034398df706b108930c95b820410040);



        marker_24d524439a2ebef8b06a1f936753ff6f.bindPopup(popup_68cef00b426d42697c66e27b0f8b4f22)
        ;




            marker_24d524439a2ebef8b06a1f936753ff6f.bindTooltip(
                `<div>
                     SP159 (Manciano) | 13.86 km | vero 344.4° | magnetico 340.5° | ubicazione provvisoria
                 </div>`,
                {
  "sticky": true,
}
            );


                {
                    const element = marker_24d524439a2ebef8b06a1f936753ff6f.getElement();
                    if (element) {
                        element.style.width = "";
                        element.style.height = "";
                        element.style.marginLeft = "";
                        element.style.marginTop = "";
                    }
                }
                marker_24d524439a2ebef8b06a1f936753ff6f.setIcon(icon_8a4a2b8f72e5dc98d912d5877c97d2bd);


            var poly_line_aa2f1d13fb6a6443b05d75145b2582a9 = L.polyline(
                [[42.48016726767645, 11.563335303045305], [42.60033, 11.51807]],
                {"bubblingMouseEvents": true, "color": "blue", "dashArray": null, "dashOffset": null, "fill": false, "fillColor": "blue", "fillOpacity": 0.2, "fillRule": "evenodd", "lineCap": "round", "lineJoin": "round", "noClip": false, "opacity": 0.6, "smoothFactor": 1.0, "stroke": true, "weight": 2}
            ).addTo(map_0391515559ffb4e1107a899f269b4a68);


            poly_line_aa2f1d13fb6a6443b05d75145b2582a9.bindTooltip(
                `<div>
                     SP159 (Manciano) | 13.86 km | vero 344.4° | magnetico 340.5° | ubicazione provvisoria
                 </div>`,
                {
  "sticky": true,
}
            );


            var marker_f1fae0d3dd13bfb025e3d22ae1278d8a = L.marker(
                [42.54624, 11.73093],
                {
}
            ).addTo(map_0391515559ffb4e1107a899f269b4a68);


            var icon_5ad9521ba01a482df9b8eb7adf5b8510 = L.AwesomeMarkers.icon(
                {
  "markerColor": "blue",
  "iconColor": "white",
  "icon": "info-sign",
  "prefix": "glyphicon",
  "extraClasses": "fa-rotate-0",
}
            );


        var popup_8e39c78de5aa23b002193e4908c39aab = L.popup({
  "maxWidth": "100%",
});



                var html_7bd0ea033b63961732c0d038c8a8cefb = $(`<div id="html_7bd0ea033b63961732c0d038c8a8cefb" style="width: 100.0%; height: 100.0%;">Campo Sportivo (Farnese) | 15.61 km | vero 61.9° | magnetico 57.9° | ubicazione provvisoria</div>`)[0];
                popup_8e39c78de5aa23b002193e4908c39aab.setContent(html_7bd0ea033b63961732c0d038c8a8cefb);



        marker_f1fae0d3dd13bfb025e3d22ae1278d8a.bindPopup(popup_8e39c78de5aa23b002193e4908c39aab)
        ;




            marker_f1fae0d3dd13bfb025e3d22ae1278d8a.bindTooltip(
                `<div>
                     Campo Sportivo (Farnese) | 15.61 km | vero 61.9° | magnetico 57.9° | ubicazione provvisoria
                 </div>`,
                {
  "sticky": true,
}
            );


                {
                    const element = marker_f1fae0d3dd13bfb025e3d22ae1278d8a.getElement();
                    if (element) {
                        element.style.width = "";
                        element.style.height = "";
                        element.style.marginLeft = "";
                        element.style.marginTop = "";
                    }
                }
                marker_f1fae0d3dd13bfb025e3d22ae1278d8a.setIcon(icon_5ad9521ba01a482df9b8eb7adf5b8510);


            var poly_line_3f3b6be60a707d9772410b257dcbaa91 = L.polyline(
                [[42.48016726767645, 11.563335303045305], [42.54624, 11.73093]],
                {"bubblingMouseEvents": true, "color": "blue", "dashArray": null, "dashOffset": null, "fill": false, "fillColor": "blue", "fillOpacity": 0.2, "fillRule": "evenodd", "lineCap": "round", "lineJoin": "round", "noClip": false, "opacity": 0.6, "smoothFactor": 1.0, "stroke": true, "weight": 2}
            ).addTo(map_0391515559ffb4e1107a899f269b4a68);


            poly_line_3f3b6be60a707d9772410b257dcbaa91.bindTooltip(
                `<div>
                     Campo Sportivo (Farnese) | 15.61 km | vero 61.9° | magnetico 57.9° | ubicazione provvisoria
                 </div>`,
                {
  "sticky": true,
}
            );


            var marker_d6bd91d2718dddc9639eef5b886ac255 = L.marker(
                [42.50969, 11.45899],
                {
}
            ).addTo(map_0391515559ffb4e1107a899f269b4a68);


            var icon_e106264f0f3a3ab2176988f49a52a6f1 = L.AwesomeMarkers.icon(
                {
  "markerColor": "red",
  "iconColor": "white",
  "icon": "info-sign",
  "prefix": "glyphicon",
  "extraClasses": "fa-rotate-0",
}
            );


        var popup_0a9b9eeea7a726470d28c0e037c764bf = L.popup({
  "maxWidth": "100%",
});



                var html_599b7de7810586923cc467b85e161a34 = $(`<div id="html_599b7de7810586923cc467b85e161a34" style="width: 100.0%; height: 100.0%;">Poggio Greppone (Vodafone) | 9.18 km | vero 291.0° | magnetico 287.0° | ubicazione provvisoria</div>`)[0];
                popup_0a9b9eeea7a726470d28c0e037c764bf.setContent(html_599b7de7810586923cc467b85e161a34);



        marker_d6bd91d2718dddc9639eef5b886ac255.bindPopup(popup_0a9b9eeea7a726470d28c0e037c764bf)
        ;




            marker_d6bd91d2718dddc9639eef5b886ac255.bindTooltip(
                `<div>
                     Poggio Greppone (Vodafone) | 9.18 km | vero 291.0° | magnetico 287.0° | ubicazione provvisoria
                 </div>`,
                {
  "sticky": true,
}
            );


                {
                    const element = marker_d6bd91d2718dddc9639eef5b886ac255.getElement();
                    if (element) {
                        element.style.width = "";
                        element.style.height = "";
                        element.style.marginLeft = "";
                        element.style.marginTop = "";
                    }
                }
                marker_d6bd91d2718dddc9639eef5b886ac255.setIcon(icon_e106264f0f3a3ab2176988f49a52a6f1);


            var poly_line_6819116618693d8f31d62523d5379e94 = L.polyline(
                [[42.48016726767645, 11.563335303045305], [42.50969, 11.45899]],
                {"bubblingMouseEvents": true, "color": "red", "dashArray": null, "dashOffset": null, "fill": false, "fillColor": "red", "fillOpacity": 0.2, "fillRule": "evenodd", "lineCap": "round", "lineJoin": "round", "noClip": false, "opacity": 0.6, "smoothFactor": 1.0, "stroke": true, "weight": 2}
            ).addTo(map_0391515559ffb4e1107a899f269b4a68);


            poly_line_6819116618693d8f31d62523d5379e94.bindTooltip(
                `<div>
                     Poggio Greppone (Vodafone) | 9.18 km | vero 291.0° | magnetico 287.0° | ubicazione provvisoria
                 </div>`,
                {
  "sticky": true,
}
            );


            var marker_7eb67a176d36ca40f2e98259cb3dbc58 = L.marker(
                [42.43929, 11.47969],
                {
}
            ).addTo(map_0391515559ffb4e1107a899f269b4a68);


            var icon_c424fd4dba4d909ae795af7ecced8727 = L.AwesomeMarkers.icon(
                {
  "markerColor": "red",
  "iconColor": "white",
  "icon": "info-sign",
  "prefix": "glyphicon",
  "extraClasses": "fa-rotate-0",
}
            );


        var popup_fc83eb6a73521737998355f3f85041dd = L.popup({
  "maxWidth": "100%",
});



                var html_eb9ca8f52dc6d02a986324db0e03560e = $(`<div id="html_eb9ca8f52dc6d02a986324db0e03560e" style="width: 100.0%; height: 100.0%;">Ristorante Il Tortello (Pescia Fiorentina) | 8.24 km | vero 236.6° | magnetico 232.6° | ubicazione provvisoria</div>`)[0];
                popup_fc83eb6a73521737998355f3f85041dd.setContent(html_eb9ca8f52dc6d02a986324db0e03560e);



        marker_7eb67a176d36ca40f2e98259cb3dbc58.bindPopup(popup_fc83eb6a73521737998355f3f85041dd)
        ;




            marker_7eb67a176d36ca40f2e98259cb3dbc58.bindTooltip(
                `<div>
                     Ristorante Il Tortello (Pescia Fiorentina) | 8.24 km | vero 236.6° | magnetico 232.6° | ubicazione provvisoria
                 </div>`,
                {
  "sticky": true,
}
            );


                {
                    const element = marker_7eb67a176d36ca40f2e98259cb3dbc58.getElement();
                    if (element) {
                        element.style.width = "";
                        element.style.height = "";
                        element.style.marginLeft = "";
                        element.style.marginTop = "";
                    }
                }
                marker_7eb67a176d36ca40f2e98259cb3dbc58.setIcon(icon_c424fd4dba4d909ae795af7ecced8727);


            var poly_line_347a6f8466ab0de3e865287ea76f52fa = L.polyline(
                [[42.48016726767645, 11.563335303045305], [42.43929, 11.47969]],
                {"bubblingMouseEvents": true, "color": "red", "dashArray": null, "dashOffset": null, "fill": false, "fillColor": "red", "fillOpacity": 0.2, "fillRule": "evenodd", "lineCap": "round", "lineJoin": "round", "noClip": false, "opacity": 0.6, "smoothFactor": 1.0, "stroke": true, "weight": 2}
            ).addTo(map_0391515559ffb4e1107a899f269b4a68);


            poly_line_347a6f8466ab0de3e865287ea76f52fa.bindTooltip(
                `<div>
                     Ristorante Il Tortello (Pescia Fiorentina) | 8.24 km | vero 236.6° | magnetico 232.6° | ubicazione provvisoria
                 </div>`,
                {
  "sticky": true,
}
            );


            var marker_0101b2bb52192ee5b80266e05b604d65 = L.marker(
                [42.50776, 11.68825],
                {
}
            ).addTo(map_0391515559ffb4e1107a899f269b4a68);


            var icon_3cea63bbf58a834f962deb6c5b1fa4b3 = L.AwesomeMarkers.icon(
                {
  "markerColor": "red",
  "iconColor": "white",
  "icon": "info-sign",
  "prefix": "glyphicon",
  "extraClasses": "fa-rotate-0",
}
            );


        var popup_8626a67f8842aa48b0472a5df72cfd3c = L.popup({
  "maxWidth": "100%",
});



                var html_e536de1c478152dcaef4613baf5112d1 = $(`<div id="html_e536de1c478152dcaef4613baf5112d1" style="width: 100.0%; height: 100.0%;">Vepre (Ischia di Castro) | 10.72 km | vero 73.3° | magnetico 69.4° | ubicazione provvisoria</div>`)[0];
                popup_8626a67f8842aa48b0472a5df72cfd3c.setContent(html_e536de1c478152dcaef4613baf5112d1);



        marker_0101b2bb52192ee5b80266e05b604d65.bindPopup(popup_8626a67f8842aa48b0472a5df72cfd3c)
        ;




            marker_0101b2bb52192ee5b80266e05b604d65.bindTooltip(
                `<div>
                     Vepre (Ischia di Castro) | 10.72 km | vero 73.3° | magnetico 69.4° | ubicazione provvisoria
                 </div>`,
                {
  "sticky": true,
}
            );


                {
                    const element = marker_0101b2bb52192ee5b80266e05b604d65.getElement();
                    if (element) {
                        element.style.width = "";
                        element.style.height = "";
                        element.style.marginLeft = "";
                        element.style.marginTop = "";
                    }
                }
                marker_0101b2bb52192ee5b80266e05b604d65.setIcon(icon_3cea63bbf58a834f962deb6c5b1fa4b3);


            var poly_line_70ee30ee6021b7f639a7420287cfd46d = L.polyline(
                [[42.48016726767645, 11.563335303045305], [42.50776, 11.68825]],
                {"bubblingMouseEvents": true, "color": "red", "dashArray": null, "dashOffset": null, "fill": false, "fillColor": "red", "fillOpacity": 0.2, "fillRule": "evenodd", "lineCap": "round", "lineJoin": "round", "noClip": false, "opacity": 0.6, "smoothFactor": 1.0, "stroke": true, "weight": 2}
            ).addTo(map_0391515559ffb4e1107a899f269b4a68);


            poly_line_70ee30ee6021b7f639a7420287cfd46d.bindTooltip(
                `<div>
                     Vepre (Ischia di Castro) | 10.72 km | vero 73.3° | magnetico 69.4° | ubicazione provvisoria
                 </div>`,
                {
  "sticky": true,
}
            );


            var marker_af50a22dcaea2a677bed14f3e0ec15d8 = L.marker(
                [42.39693, 11.53469],
                {
}
            ).addTo(map_0391515559ffb4e1107a899f269b4a68);


            var icon_336c961579cdfcea4c5ba159a630aa7e = L.AwesomeMarkers.icon(
                {
  "markerColor": "red",
  "iconColor": "white",
  "icon": "info-sign",
  "prefix": "glyphicon",
  "extraClasses": "fa-rotate-0",
}
            );


        var popup_4971ccb3cd437db9df14cda580df07ca = L.popup({
  "maxWidth": "100%",
});



                var html_68c758b2ee83edf2f3e0d62021d60b42 = $(`<div id="html_68c758b2ee83edf2f3e0d62021d60b42" style="width: 100.0%; height: 100.0%;">Montalto di Castro (Vodafone) | 9.54 km | vero 194.3° | magnetico 190.3° | ubicazione provvisoria</div>`)[0];
                popup_4971ccb3cd437db9df14cda580df07ca.setContent(html_68c758b2ee83edf2f3e0d62021d60b42);



        marker_af50a22dcaea2a677bed14f3e0ec15d8.bindPopup(popup_4971ccb3cd437db9df14cda580df07ca)
        ;




            marker_af50a22dcaea2a677bed14f3e0ec15d8.bindTooltip(
                `<div>
                     Montalto di Castro (Vodafone) | 9.54 km | vero 194.3° | magnetico 190.3° | ubicazione provvisoria
                 </div>`,
                {
  "sticky": true,
}
            );


                {
                    const element = marker_af50a22dcaea2a677bed14f3e0ec15d8.getElement();
                    if (element) {
                        element.style.width = "";
                        element.style.height = "";
                        element.style.marginLeft = "";
                        element.style.marginTop = "";
                    }
                }
                marker_af50a22dcaea2a677bed14f3e0ec15d8.setIcon(icon_336c961579cdfcea4c5ba159a630aa7e);


            var poly_line_107a603f1630a5603dd526ab9fccf9d2 = L.polyline(
                [[42.48016726767645, 11.563335303045305], [42.39693, 11.53469]],
                {"bubblingMouseEvents": true, "color": "red", "dashArray": null, "dashOffset": null, "fill": false, "fillColor": "red", "fillOpacity": 0.2, "fillRule": "evenodd", "lineCap": "round", "lineJoin": "round", "noClip": false, "opacity": 0.6, "smoothFactor": 1.0, "stroke": true, "weight": 2}
            ).addTo(map_0391515559ffb4e1107a899f269b4a68);


            poly_line_107a603f1630a5603dd526ab9fccf9d2.bindTooltip(
                `<div>
                     Montalto di Castro (Vodafone) | 9.54 km | vero 194.3° | magnetico 190.3° | ubicazione provvisoria
                 </div>`,
                {
  "sticky": true,
}
            );
