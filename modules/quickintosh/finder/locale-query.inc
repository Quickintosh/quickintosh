/* Compiled inside nautilus-query.c so every query filter survives a restart. */
#include "locale-native.h"
GVariant *qi_locale_query_snapshot(NautilusQuery *self) {
    GVariantBuilder b,mimes,dates;g_variant_builder_init(&b,G_VARIANT_TYPE_VARDICT);
    qi_put(&b,"text",g_variant_new_string(self->text ? self->text:""));
    g_autofree char *uri=self->location ? g_file_get_uri(self->location):g_strdup("");
    qi_put(&b,"location",g_variant_new_string(uri));
    qi_put(&b,"hidden",g_variant_new_boolean(self->show_hidden));
    qi_put(&b,"recursion",g_variant_new_int32(self->recursion_tradeoff));
    qi_put(&b,"time-type",g_variant_new_int32(self->search_type));
    qi_put(&b,"content",g_variant_new_boolean(self->search_content));
    g_variant_builder_init(&mimes,G_VARIANT_TYPE_STRING_ARRAY);
    for(guint i=0;self->mime_types && i<self->mime_types->len;i++)
        g_variant_builder_add(&mimes,"s",(char*)g_ptr_array_index(self->mime_types,i));
    qi_put(&b,"mimes",g_variant_builder_end(&mimes));
    g_variant_builder_init(&dates,G_VARIANT_TYPE_STRING_ARRAY);
    for(guint i=0;self->date_range && i<self->date_range->len;i++) {
        g_autofree char *date=g_date_time_format_iso8601(g_ptr_array_index(self->date_range,i));
        g_variant_builder_add(&dates,"s",date);
    }
    qi_put(&b,"dates",g_variant_builder_end(&dates));
    return g_variant_ref_sink(g_variant_builder_end(&b));
}
NautilusQuery *qi_locale_query_restore(GVariant *state) {
    NautilusQuery *self=nautilus_query_new();
    nautilus_query_set_text(self,qi_string(state,"text"));
    const char *uri=qi_string(state,"location");
    if(*uri)self->location=g_file_new_for_uri(uri);
    self->show_hidden=qi_bool(state,"hidden");
    self->recursion_tradeoff=qi_int(state,"recursion");
    self->search_type=qi_int(state,"time-type");
    self->search_content=qi_bool(state,"content");
    g_autoptr(GVariant) mimes=g_variant_lookup_value(state,"mimes",G_VARIANT_TYPE_STRING_ARRAY);
    if(mimes)for(gsize i=0;i<g_variant_n_children(mimes);i++) {
        const char *mime;g_variant_get_child(mimes,i,"&s",&mime);
        g_ptr_array_add(self->mime_types,g_strdup(mime));
    }
    g_autoptr(GVariant) dates=g_variant_lookup_value(state,"dates",G_VARIANT_TYPE_STRING_ARRAY);
    if(dates && g_variant_n_children(dates)) {
        g_clear_pointer(&self->date_range,g_ptr_array_unref);
        self->date_range=g_ptr_array_new_with_free_func((GDestroyNotify)g_date_time_unref);
        for(gsize i=0;i<g_variant_n_children(dates);i++) {
            const char *date;g_variant_get_child(dates,i,"&s",&date);
            GDateTime *value=g_date_time_new_from_iso8601(date,NULL);
            if(value)g_ptr_array_add(self->date_range,value);
        }
    }
    return self;
}
